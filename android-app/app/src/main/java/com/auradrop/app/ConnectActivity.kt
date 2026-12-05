package com.auradrop.app

import android.content.Intent
import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.button.MaterialButton
import com.google.android.material.textfield.TextInputEditText
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions

class ConnectActivity : AppCompatActivity() {
    private val prefs by lazy { getSharedPreferences("auradrop_prefs", MODE_PRIVATE) }

    private val qrLauncher = registerForActivityResult(ScanContract()) { res ->
        val raw = res.contents
        if (!raw.isNullOrBlank()) {
            openUrl(raw.trim())
        } else {
            Toast.makeText(this, "تم إلغاء المسح", Toast.LENGTH_SHORT).show()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_connect)

        val etUrl = findViewById<TextInputEditText>(R.id.etServerUrl)
        val saved = prefs.getString("last_url", "") ?: ""
        if (saved.isNotBlank()) {
            etUrl.setText(saved)
        }

        findViewById<MaterialButton>(R.id.btnScanQr).setOnClickListener {
            val opts = ScanOptions().apply {
                setPrompt("وجّه الكاميرا نحو رمز QR الخاص بسيرفر AuraDrop")
                setBeepEnabled(true)
                setOrientationLocked(false)
            }
            qrLauncher.launch(opts)
        }

        findViewById<MaterialButton>(R.id.btnShortDomain).setOnClickListener {
            openUrl("http://wse.monaim:8090/j")
        }

        findViewById<MaterialButton>(R.id.btnConnect).setOnClickListener {
            val u = etUrl.text?.toString()?.trim() ?: ""
            if (u.startsWith("http://") || u.startsWith("https://")) {
                openUrl(u)
            } else {
                Toast.makeText(this, "أدخل رابطاً يبدأ بـ http://", Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun openUrl(url: String) {
        prefs.edit().putString("last_url", url).apply()
        startActivity(Intent(this, MainActivity::class.java).putExtra("url", url))
    }
}
