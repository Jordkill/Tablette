package fr.panneau;

import android.app.*;
import android.content.*;
import android.net.Uri;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.*;
import android.widget.*;

public class Main extends Activity {
    WebView web;

    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.addJavascriptInterface(this, "App");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, String url) { return true; }
            @Override public void onReceivedError(WebView v, int code, String d, String url) { adresse(); }
        });
        setContentView(web);
        String url = getPreferences(0).getString("url", "");
        if (url.isEmpty()) adresse(); else web.loadUrl(url);
    }

    @Override public void onWindowFocusChanged(boolean f) {
        super.onWindowFocusChanged(f);
        if (f) getWindow().getDecorView().setSystemUiVisibility(4 | 2 | 4096);
    }

    @JavascriptInterface public void adresse() {
        runOnUiThread(new Runnable() { public void run() {
            final EditText t = new EditText(Main.this);
            t.setSingleLine();
            t.setText(getPreferences(0).getString("url", "http://"));
            new AlertDialog.Builder(Main.this).setTitle("Adresse affichée sur le PC").setView(t)
                .setPositiveButton("Se connecter", new DialogInterface.OnClickListener() {
                    public void onClick(DialogInterface d, int w) {
                        String url = t.getText().toString().trim();
                        getPreferences(0).edit().putString("url", url).apply();
                        web.loadUrl(url);
                    }
                }).show();
        }});
    }

    @JavascriptInterface public void ecran() {
        Intent i = getPackageManager().getLaunchIntentForPackage("ph.spacedesk.beta");
        if (i == null) i = new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=ph.spacedesk.beta"));
        try { startActivity(i); } catch (ActivityNotFoundException e) { }
    }
}
