package android.webkit;
/** Заглушка API 24 только для компиляции. */
public abstract class ServiceWorkerController {
  public static ServiceWorkerController getInstance() { throw new RuntimeException("stub"); }
  public abstract void setServiceWorkerClient(ServiceWorkerClient client);
}
