package com.pranjal.pccompanion;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/**
 * PC Companion Dock.
 *
 * The app is a full-screen, always-awake shell around the dock page that the
 * PC Companion server serves at http://PC_IP:8000/dock. Because the UI lives on
 * the PC, updating the dashboard never needs a new APK - only the server.
 */
public class MainActivity extends Activity {

    private static final String PREFS = "pc_companion";
    private static final String KEY_HOST = "host";
    private static final String SETUP_URL = "file:///android_asset/setup.html";

    private WebView webView;
    private SharedPreferences prefs;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private volatile String lastError = "";

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        // A dock should never let the screen turn off
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        prefs = getSharedPreferences(PREFS, MODE_PRIVATE);

        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#0b0d10"));
        setContentView(webView);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);   // remembers the access code
        settings.setAllowFileAccess(true);     // for the bundled setup screen
        settings.setCacheMode(WebSettings.LOAD_NO_CACHE);

        webView.addJavascriptInterface(new Bridge(), "AndroidDock");
        webView.setWebChromeClient(new WebChromeClient());
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) {
                    showSetup("Couldn't reach your PC at " + savedHost()
                            + ". Is PC Companion running and are both devices on the same Wi-Fi?");
                }
            }

            @Override
            public void onReceivedHttpError(WebView view, WebResourceRequest request, WebResourceResponse response) {
                if (request.isForMainFrame() && response.getStatusCode() == 404) {
                    showSetup("Connected, but this PC Companion version has no dock page. Update the PC app.");
                }
            }
        });

        hideSystemBars();

        String host = savedHost();
        if (host.isEmpty()) {
            showSetup("");
        } else {
            openDock(host);
        }
    }

    private String savedHost() {
        return prefs.getString(KEY_HOST, "");
    }

    private void openDock(String host) {
        lastError = "";
        webView.loadUrl("http://" + host + "/dock");
    }

    private void showSetup(String error) {
        lastError = error;
        webView.loadUrl(SETUP_URL);
    }

    /** Accepts "192.168.1.5", "192.168.1.5:8000" or "http://192.168.1.5:8000/". */
    private static String normalizeHost(String input) {
        String host = input == null ? "" : input.trim();
        host = host.replaceFirst("(?i)^https?://", "");
        int slash = host.indexOf('/');
        if (slash >= 0) {
            host = host.substring(0, slash);
        }
        if (!host.isEmpty() && !host.contains(":")) {
            host = host + ":8000";
        }
        return host;
    }

    /** Functions the web pages can call through window.AndroidDock. */
    public class Bridge {
        @JavascriptInterface
        public String getHost() {
            return savedHost();
        }

        @JavascriptInterface
        public String getLastError() {
            return lastError;
        }

        @JavascriptInterface
        public void connect(String input) {
            final String host = normalizeHost(input);
            if (host.isEmpty()) {
                return;
            }
            prefs.edit().putString(KEY_HOST, host).apply();
            handler.post(() -> openDock(host));
        }

        @JavascriptInterface
        public void changePc() {
            handler.post(() -> showSetup(""));
        }
    }

    @SuppressWarnings("deprecation")
    private void hideSystemBars() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            WindowInsetsController controller = getWindow().getInsetsController();
            if (controller != null) {
                controller.hide(WindowInsets.Type.systemBars());
                controller.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                            | View.SYSTEM_UI_FLAG_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                            | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
        }
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) {
            hideSystemBars();
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        webView.onResume();
    }

    @Override
    protected void onPause() {
        webView.onPause();
        super.onPause();
    }

    @SuppressWarnings("deprecation")
    @Override
    public void onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        webView.destroy();
        super.onDestroy();
    }
}
