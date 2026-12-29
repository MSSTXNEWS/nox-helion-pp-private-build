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
import android.graphics.Rect;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.util.Base64;
import android.view.View;
import android.view.ViewTreeObserver;
import android.view.WindowInsets;
import android.view.WindowManager;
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

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("nox", MODE_PRIVATE);
        applyServer(prefs.getString("server", ""));
        useCutout();

        root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(10, 5, 6));
        web = new WebView(this);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        watchInsets();

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setSupportMultipleWindows(false);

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
            String js = "window.NOX_API = { base: " + JSONObject.quote(server) + ", council: '', planner: '', ship: '' };\n";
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
                    if ("settings".equals(u.getSchemeSpecificPart())) showSettings();
                    else if ("download".equals(u.getSchemeSpecificPart())) pullDownload();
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
        web.evaluateJavascript("!!(window.__noxBack&&window.__noxBack())", new ValueCallback<String>() {
            public void onReceiveValue(String closed) {
                if ("true".equals(closed)) return;
                if (web.canGoBack()) web.goBack();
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

    private void showSettings() {
        final EditText field = new EditText(this);
        field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        field.setHint("https://адрес-сервера");
        field.setText(server);
        final AlertDialog d = new AlertDialog.Builder(this)
                .setTitle("Адрес сервера NOX")
                .setMessage("Пусто — без сервера («Нет данных»).\nhttp:// передаёт данные без шифрования, микрофон при нём не работает.\nУ каждого адреса своё локальное хранилище: история другого адреса не видна, пока не вернёте его.")
                .setView(field)
                .setPositiveButton("Сохранить", null)
                .setNegativeButton("Отмена", (DialogInterface.OnClickListener) null)
                .create();
        d.show();
        d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                String value = normalize(field.getText().toString());
                if (value == null) {
                    field.setError("Нужен адрес вида https://host[:порт][/путь]");
                    return;
                }
                prefs.edit().putString("server", value).apply();
                applyServer(value);
                d.dismiss();
                clearHistory = true;
                loadHome();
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

    /* ---------- экран ---------- */

    /** вырезы: поля android-23.jar не знают про них, поэтому reflection (API 28+) */
    private void useCutout() {
        try {
            WindowManager.LayoutParams lp = getWindow().getAttributes();
            WindowManager.LayoutParams.class.getField("layoutInDisplayCutoutMode").setInt(lp, 1); // SHORT_EDGES
            getWindow().setAttributes(lp);
        } catch (Exception ignored) {
            // API < 28: вырезов нет
        }
    }

    private void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    private int safeInset(WindowInsets in, String side) {
        try {
            Object cut = WindowInsets.class.getMethod("getDisplayCutout").invoke(in);
            return cut == null ? 0 : (Integer) cut.getClass().getMethod("getSafeInset" + side).invoke(cut);
        } catch (Exception e) {
            return 0;
        }
    }

    /** отступы под вырез и под клавиатуру (в полном экране adjustResize сам не срабатывает) */
    private void watchInsets() {
        root.getViewTreeObserver().addOnGlobalLayoutListener(new ViewTreeObserver.OnGlobalLayoutListener() {
            public void onGlobalLayout() {
                WindowInsets in = root.getRootWindowInsets();
                int l = 0, t = 0, r = 0, b = 0;
                if (in != null) {
                    l = safeInset(in, "Left");
                    t = safeInset(in, "Top");
                    r = safeInset(in, "Right");
                    b = safeInset(in, "Bottom");
                }
                Rect visible = new Rect();
                root.getWindowVisibleDisplayFrame(visible);
                int[] pos = new int[2];
                root.getLocationOnScreen(pos);
                int covered = pos[1] + root.getHeight() - visible.bottom;
                if (covered > 150 * getResources().getDisplayMetrics().density) b = covered;
                if (l != root.getPaddingLeft() || t != root.getPaddingTop()
                        || r != root.getPaddingRight() || b != root.getPaddingBottom()) {
                    root.setPadding(l, t, r, b);
                }
            }
        });
    }

    @Override
    public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) immersive();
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
