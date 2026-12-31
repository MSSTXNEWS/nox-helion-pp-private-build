package app.nox.helion;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.util.Base64;
import android.view.View;
import android.widget.ImageView;
import android.webkit.*;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.Toast;

import org.json.JSONObject;
import org.json.JSONTokener;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

public class MainActivity extends Activity {
    /** Виртуальный адрес, когда сервер не задан (домен зарезервирован Google под локальные assets). */
    private static final String LOCAL = "https://appassets.androidplatform.net";
    private static final int REQ_FILE = 1, REQ_SAVE = 2, REQ_MIC = 3;

    private FrameLayout root;
    private WebView web;
    private SharedPreferences prefs;
    private volatile String server = "";   // "" = не задан
    private volatile String origin = LOCAL;
    private ValueCallback<Uri[]> fileCallback;
    private PermissionRequest micRequest;
    private byte[] pendingSave;
    private boolean clearHistory;
    private ImageView splash;
    private boolean pageReady;
    private String pendingShare;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("nox", MODE_PRIVATE);
        applyServer(prefs.getString("server", ""));

        root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(10, 5, 6));
        web = new WebView(this);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        web.setBackgroundColor(Color.rgb(10, 5, 6));
        splash = new ImageView(this);
        splash.setImageResource(getResources().getIdentifier("splash_sun", "drawable", getPackageName()));
        splash.setScaleType(ImageView.ScaleType.CENTER);
        splash.setBackgroundColor(Color.rgb(10, 5, 6));
        root.addView(splash, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        // страница сама сообщает о готовности (nox-app:ready); запасной срок — чтобы заставка не зависла
        root.postDelayed(new Runnable() {
            public void run() {
                hideSplash();
            }
        }, 8000);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setSupportMultipleWindows(false);
        // без «мыла»: вёрстка по meta viewport в родной плотности экрана, без подгонки масштабом; кадры растрируются заранее
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(false);
        s.setSupportZoom(false);
        s.setOffscreenPreRaster(true);

        web.setWebViewClient(new Client());
        web.setWebChromeClient(new Chrome());
        web.setDownloadListener(new DownloadListener() {
            public void onDownloadStart(String url, String ua, String cd, String mime, long len) {
                if (url.startsWith("http")) openExternal(Uri.parse(url));
            }
        });
        // запросы service worker идут мимо WebViewClient: sw.js не отдаём, чтобы сервер не подменил вложенный веб
        ServiceWorkerController.getInstance().setServiceWorkerClient(new ServiceWorkerClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebResourceRequest r) {
                return intercept(r);
            }
        });

        if (state == null || web.restoreState(state) == null) loadHome();
        if (state == null) takeShare(getIntent());
    }

    private void hideSplash() {
        if (splash == null) return;
        final ImageView v = splash;
        splash = null;
        v.animate().alpha(0f).setDuration(220).withEndAction(new Runnable() {
            public void run() {
                root.removeView(v);
            }
        });
    }

    /* ---------- «Поделиться» ---------- */

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        takeShare(intent);
    }

    private void takeShare(Intent i) {
        if (i == null || !Intent.ACTION_SEND.equals(i.getAction())
                || (i.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return;
        CharSequence text = i.getCharSequenceExtra(Intent.EXTRA_TEXT);
        if (text == null || text.length() == 0) return;
        String subject = i.getStringExtra(Intent.EXTRA_SUBJECT);
        pendingShare = (subject == null || subject.isEmpty() ? "" : subject + "\n") + text;
        i.removeExtra(Intent.EXTRA_TEXT);
        deliverShare();
    }

    private void deliverShare() {
        if (!pageReady || pendingShare == null) return;
        web.evaluateJavascript("window.__noxShared&&window.__noxShared(" + JSONObject.quote(pendingShare) + ")", null);
        pendingShare = null;
    }

    private void shareOut(String text) {
        Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text);
        startActivity(Intent.createChooser(i, "Поделиться"));
    }

    private void applyServer(String value) {
        server = value == null ? "" : value;
        if (server.isEmpty()) {
            origin = LOCAL;
        } else {
            Uri u = Uri.parse(server);
            // origin = сам сервер: статика из APK, API идёт в сеть, CORS на сервере не нужен
            origin = u.getScheme() + "://" + u.getEncodedAuthority();
        }
    }

    private void loadHome() {
        web.loadUrl(origin + "/index.html#/home");
    }

    /* ---------- отдача assets ---------- */

    private static int port(Uri u) {
        return u.getPort() != -1 ? u.getPort() : "https".equals(u.getScheme()) ? 443 : 80;
    }

    private boolean sameOrigin(Uri u) {
        Uri o = Uri.parse(origin);
        return u.getScheme() != null && u.getHost() != null && u.getScheme().equalsIgnoreCase(o.getScheme())
                && u.getHost().equalsIgnoreCase(o.getHost()) && port(u) == port(o);
    }

    private WebResourceResponse intercept(WebResourceRequest r) {
        Uri u = r.getUrl();
        if (!sameOrigin(u)) {
            // открытый http — только на адрес, который задал сам пользователь
            return "http".equalsIgnoreCase(u.getScheme()) ? status(403, "Forbidden") : null;
        }
        String method = r.getMethod();
        if (!"GET".equals(method) && !"HEAD".equals(method)) return null;
        String path = assetPath(u);
        if (path == null) return status(404, "Not Found");
        if (path.equals("sw.js")) return status(404, "Not Found");
        if (path.equals("config.runtime.js")) {
            String js = "window.NOX_API = { base: " + JSONObject.quote(server) + ", council: '', planner: '', ship: '' };\n"
                    + "window.NOX_APP = { server: " + JSONObject.quote(server) + ", setup: " + prefs.contains("server") + " };\n";
            return ok("text/javascript", bytes(js));
        }
        try {
            if (path.equals("__nox_android.js")) return ok("text/javascript", getAssets().open("android.js"));
            InputStream in = getAssets().open(assetName(path));
            String mime = mime(path);
            return ok(mime, "text/html".equals(mime) ? inject(in) : in);
        } catch (IOException e) {
            // не из APK: при заданном сервере это его маршрут (/api/…), иначе файла просто нет
            return server.isEmpty() ? status(404, "Not Found") : null;
        }
    }

    private static String assetPath(Uri u) {
        String p = u.getPath();
        if (p == null || p.contains("..")) return null;
        while (p.startsWith("/")) p = p.substring(1);
        if (p.isEmpty() || p.endsWith("/")) p += "index.html";
        return p;
    }

    private static String assetName(String path) {
        return "www/" + (path.endsWith(".gz") ? path + ".bin" : path);
    }

    private boolean isAsset(Uri u) {
        String p = assetPath(u);
        if (p == null) return false;
        try {
            getAssets().open(assetName(p)).close();
            return true;
        } catch (IOException e) {
            return false;
        }
    }

    private static InputStream inject(InputStream in) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[65536];
        for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
        in.close();
        String html = out.toString("UTF-8");
        String low = html.toLowerCase(Locale.ROOT);
        int at = low.indexOf("<head>");
        if (at < 0) at = low.indexOf("<head ");
        if (at < 0) at = low.indexOf("<!doctype");
        at = at < 0 ? 0 : html.indexOf('>', at) + 1;
        return bytes(html.substring(0, at) + "<script src=\"/__nox_android.js\"></script>" + html.substring(at));
    }

    private static InputStream bytes(String s) {
        try {
            return new ByteArrayInputStream(s.getBytes("UTF-8"));
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    private static WebResourceResponse ok(String mime, InputStream in) {
        Map<String, String> h = new HashMap<String, String>();
        h.put("Cache-Control", "no-store");
        boolean text = mime.startsWith("text/") || mime.contains("json") || mime.contains("xml");
        return new WebResourceResponse(mime, text ? "utf-8" : null, 200, "OK", h, in);
    }

    private static WebResourceResponse status(int code, String reason) {
        return new WebResourceResponse("text/plain", "utf-8", code, reason, new HashMap<String, String>(), bytes(reason));
    }

    private static String mime(String p) {
        String e = p.substring(p.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT);
        if (e.equals("gz")) return "application/gzip";
        if (e.equals("js") || e.equals("mjs")) return "text/javascript";
        if (e.equals("css")) return "text/css";
        if (e.equals("html")) return "text/html";
        if (e.equals("json") || e.equals("map")) return "application/json";
        if (e.equals("webmanifest")) return "application/manifest+json";
        if (e.equals("svg")) return "image/svg+xml";
        if (e.equals("wasm")) return "application/wasm";
        if (e.equals("woff2")) return "font/woff2";
        if (e.equals("woff")) return "font/woff";
        if (e.equals("ttf")) return "font/ttf";
        if (e.equals("otf")) return "font/otf";
        String m = MimeTypeMap.getSingleton().getMimeTypeFromExtension(e);
        return m != null ? m : "application/octet-stream";
    }

    /* ---------- навигация ---------- */

    private class Client extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            return intercept(r);
        }

        // API 24: в android-23.jar метода нет, поэтому без @Override — ART перекрывает по сигнатуре
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            String scheme = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
            if (scheme.equals("nox-app")) {
                String page = v.getUrl();
                if (r.isForMainFrame() && page != null && sameOrigin(Uri.parse(page))) {
                    command(u.toString().substring("nox-app:".length()));
                }
                return true;
            }
            if (!r.isForMainFrame()) return false;
            if (sameOrigin(u) && isAsset(u)) return false;
            openExternal(u);
            return true;
        }

        @Override
        public void doUpdateVisitedHistory(WebView v, String url, boolean reload) {
            if (clearHistory) {
                clearHistory = false;
                v.clearHistory();
            }
        }
    }

    private void command(String raw) {
        int q = raw.indexOf('?');
        String name = q < 0 ? raw : raw.substring(0, q);
        String arg = q < 0 || raw.length() < q + 3 ? "" : Uri.decode(raw.substring(q + 3));
        if (name.equals("download")) pullDownload();
        else if (name.equals("share") && !arg.isEmpty()) shareOut(arg);
        else if (name.equals("check")) checkServer(arg);
        else if (name.equals("save")) confirmServer(arg);
        else if (name.equals("ready")) {
            pageReady = true;
            hideSplash();
            deliverShare();
        }
    }

    private void openExternal(Uri u) {
        String s = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
        if (!s.equals("http") && !s.equals("https") && !s.equals("mailto") && !s.equals("tel")) return;
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE));
        } catch (ActivityNotFoundException e) {
            toast("Нет приложения для ссылки");
        }
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("window.__noxBack?!!window.__noxBack():null", new ValueCallback<String>() {
            public void onReceiveValue(String handled) {
                if ("true".equals(handled)) return;
                // false — мы на Главной; null — страница не загрузилась, идём по истории WebView
                if (!"false".equals(handled) && web.canGoBack()) web.goBack();
                else moveTaskToBack(true);
            }
        });
    }

    /* ---------- файлы и микрофон ---------- */

    private class Chrome extends WebChromeClient {
        @Override
        public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
            if (fileCallback != null) fileCallback.onReceiveValue(null);
            fileCallback = cb;
            Intent i = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
            java.util.ArrayList<String> types = new java.util.ArrayList<String>();
            String[] accept = p.getAcceptTypes();
            boolean onlyMime = accept != null && accept.length > 0;
            if (onlyMime) for (String t : accept) {
                if (t.indexOf('/') > 0) types.add(t);
                else onlyMime = false;   // расширения вида .md — не сужаем, иначе файл не выбрать
            }
            if (onlyMime && !types.isEmpty()) i.putExtra(Intent.EXTRA_MIME_TYPES, types.toArray(new String[0]));
            i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
            try {
                startActivityForResult(i, REQ_FILE);
            } catch (ActivityNotFoundException e) {
                fileCallback = null;
                return false;
            }
            return true;
        }

        @Override
        public void onPermissionRequest(PermissionRequest req) {
            boolean audio = false;
            for (String r : req.getResources()) audio |= PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r);
            if (!audio || !sameOrigin(req.getOrigin())) {
                req.deny();
                return;
            }
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                req.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            } else {
                if (micRequest != null) micRequest.deny();
                micRequest = req;
                requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_MIC);
            }
        }

        @Override
        public void onPermissionRequestCanceled(PermissionRequest req) {
            if (micRequest == req) micRequest = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        if (code != REQ_MIC || micRequest == null) return;
        if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) {
            micRequest.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
        } else {
            micRequest.deny();
        }
        micRequest = null;
    }

    private void pullDownload() {
        if (pendingSave != null) return;   // предыдущий диалог ещё открыт — заберём после него
        web.evaluateJavascript("JSON.stringify((window.__noxDl||[]).shift()||null)", new ValueCallback<String>() {
            public void onReceiveValue(String v) {
                try {
                    Object s = new JSONTokener(v).nextValue();
                    if (!(s instanceof String) || "null".equals(s) || pendingSave != null) return;
                    JSONObject o = new JSONObject((String) s);
                    pendingSave = Base64.decode(o.getString("d"), Base64.DEFAULT);
                    String type = o.optString("t").split(";")[0];
                    Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                            .setType(type.isEmpty() ? "application/octet-stream" : type)
                            .putExtra(Intent.EXTRA_TITLE, o.getString("n"));
                    startActivityForResult(i, REQ_SAVE);
                } catch (Exception e) {
                    pendingSave = null;
                    toast("Не удалось сохранить файл");
                }
            }
        });
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        if (code == REQ_FILE && fileCallback != null) {
            Uri[] uris = null;
            if (result == RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    uris = new Uri[data.getClipData().getItemCount()];
                    for (int i = 0; i < uris.length; i++) uris[i] = data.getClipData().getItemAt(i).getUri();
                } else if (data.getData() != null) {
                    uris = new Uri[]{data.getData()};
                }
            }
            fileCallback.onReceiveValue(uris);
            fileCallback = null;
        } else if (code == REQ_SAVE) {
            if (result == RESULT_OK && data != null && data.getData() != null && pendingSave != null) {
                try {
                    OutputStream out = getContentResolver().openOutputStream(data.getData());
                    out.write(pendingSave);
                    out.close();
                    toast("Файл сохранён");
                } catch (Exception e) {
                    toast("Не удалось сохранить файл");
                }
            }
            pendingSave = null;
            pullDownload();
        }
    }

    /* ---------- адрес сервера ---------- */

    private void confirmServer(String raw) {
        final String value = normalize(raw);
        if (value == null) {
            toast("Нужен адрес вида https://host[:порт][/путь]");
            return;
        }
        if (value.equals(server)) {
            prefs.edit().putString("server", value).apply();
            if (!value.isEmpty()) toast("Этот адрес уже подключён");
            return;
        }
        // подтверждает человек в системном окне: ссылка со страницы не может сменить сервер сама
        new AlertDialog.Builder(this)
                .setTitle(value.isEmpty() ? "Отключить сервер?" : "Подключить сервер?")
                .setMessage(value.isEmpty() ? "Приложение будет работать без сервера." : value)
                .setPositiveButton("Да", new DialogInterface.OnClickListener() {
                    public void onClick(DialogInterface d, int which) {
                        prefs.edit().putString("server", value).apply();
                        applyServer(value);
                        pageReady = false;
                        clearHistory = true;
                        loadHome();
                    }
                })
                .setNegativeButton("Отмена", (DialogInterface.OnClickListener) null)
                .show();
    }

    private void checkServer(String raw) {
        final String value = normalize(raw);
        if (value == null || value.isEmpty()) {
            checked(false, "Нужен адрес вида https://host[:порт][/путь]");
            return;
        }
        new Thread(new Runnable() {
            public void run() {
                HttpURLConnection c = null;
                try {
                    long t0 = System.currentTimeMillis();
                    c = (HttpURLConnection) new URL(value + "/v7/health").openConnection();
                    c.setConnectTimeout(6000);
                    c.setReadTimeout(6000);
                    int code = c.getResponseCode();
                    long ms = System.currentTimeMillis() - t0;
                    String type = String.valueOf(c.getContentType());
                    if (code == 200 && type.contains("json")) checked(true, "Связь есть: NOX отвечает (" + ms + " мс)");
                    else checked(false, "Сервер доступен, но /v7/health вернул HTTP " + code
                            + (code == 200 ? " не в формате NOX" : "") + " — проверьте адрес");
                } catch (Exception e) {
                    checked(false, "Нет связи: " + e.getClass().getSimpleName()
                            + (e.getMessage() == null ? "" : " — " + e.getMessage()));
                } finally {
                    if (c != null) c.disconnect();
                }
            }
        }).start();
    }

    private void checked(final boolean ok, final String text) {
        runOnUiThread(new Runnable() {
            public void run() {
                if (web == null) return;
                web.evaluateJavascript("window.__noxCheck&&window.__noxCheck({ok:" + ok + ",text:" + JSONObject.quote(text) + "})", null);
            }
        });
    }

    private static String normalize(String s) {
        s = s.trim().replaceAll("/+$", "");
        if (s.isEmpty()) return "";
        if (!s.contains("://")) s = "https://" + s;
        Uri u = Uri.parse(s);
        String scheme = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
        if (!(scheme.equals("http") || scheme.equals("https")) || u.getHost() == null || u.getHost().isEmpty()
                || u.getUserInfo() != null || u.getQuery() != null || u.getFragment() != null || s.contains(" ")
                || "appassets.androidplatform.net".equalsIgnoreCase(u.getHost())) return null;
        return scheme + s.substring(s.indexOf("://"));
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    protected void onDestroy() {
        root.removeView(web);
        web.destroy();
        super.onDestroy();
    }

    private void toast(String s) {
        Toast.makeText(this, s, Toast.LENGTH_SHORT).show();
    }
}
