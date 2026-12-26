package com.seryojahm.s26ultracamera

import android.app.AlertDialog
import android.content.ContentValues
import android.content.Intent
import android.content.ClipData
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.view.Gravity
import android.view.View
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class MainActivity : ComponentActivity() {
    private val bg = Color.rgb(9, 10, 15)
    private val panel = Color.rgb(22, 23, 32)
    private val textMain = Color.rgb(246, 244, 255)
    private val textMuted = Color.rgb(166, 165, 181)
    private val violet = Color.rgb(183, 168, 255)
    private var photoUri: Uri? = null
    private var videoUri: Uri? = null
    private lateinit var statusText: TextView
    private lateinit var capabilityText: TextView

    private val photoLauncher = registerForActivityResult(ActivityResultContracts.TakePicture()) { saved ->
        val uri = photoUri
        if (saved && uri != null) {
            contentResolver.update(uri, ContentValues().apply {
                put(MediaStore.Images.Media.IS_PENDING, 0)
            }, null, null)
            status("Фото передано штатной камере и сохранено в Pictures/S 26 Ultra.")
        } else {
            uri?.let { contentResolver.delete(it, null, null) }
            status("Съёмка отменена.")
        }
    }

    private val videoLauncher = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val uri = videoUri
        if (result.resultCode == RESULT_OK && uri != null) {
            contentResolver.update(uri, ContentValues().apply {
                put(MediaStore.Video.Media.IS_PENDING, 0)
            }, null, null)
            status("Видео сохранено в Movies/S 26 Ultra.")
        } else {
            uri?.let { contentResolver.delete(it, null, null) }
            status("Запись видео отменена.")
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = bg
        window.decorView.systemUiVisibility = 0
        buildUi()
        refreshCapabilities()
    }

    private fun buildUi() {
        val scroll = ScrollView(this).apply {
            setBackgroundColor(bg)
            isFillViewport = true
        }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(18), dp(20), dp(28))
        }
        scroll.addView(root)
        setContentView(scroll)

        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val brand = label("S 26 ULTRA", 17f, textMain, true)
        brand.letterSpacing = 0.14f
        top.addView(brand, LinearLayout.LayoutParams(0, dp(44), 1f))
        top.addView(pill("CAMERA", violet))
        root.addView(top)

        root.addView(space(22))
        root.addView(label("КАМЕРА НОВОГО УРОВНЯ", 11f, violet, true))
        root.addView(space(7))
        root.addView(label("Снимай на\nлучшую камеру телефона", 31f, textMain, true).apply {
            letterSpacing = -0.025f
        })
        root.addView(space(9))
        root.addView(label(
            "Для максимального качества приложение открывает штатную камеру телефона — с её объективами, обработкой и режимами.",
            14f, textMuted, false
        ))
        root.addView(space(22))

        addAction(root, "ОТКРЫТЬ ШТАТНУЮ КАМЕРУ", "Полный интерфейс камеры телефона и её собственные режимы", true) {
            openStockCamera()
        }
        addAction(root, "СФОТОГРАФИРОВАТЬ В ПОЛНОМ РАЗМЕРЕ", "Штатная камера сохраняет оригинальный файл в галерею", false) {
            captureFullResolutionPhoto()
        }

        root.addView(space(8))
        val row1 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        root.addView(row1)
        addCompactAction(row1, "ВИДЕО", "Запись штатной камерой", 1f) { captureVideo() }
        addCompactAction(row1, "ТАЙМЛАПС", "Режим камеры телефона", 1f) { openVideoCamera("Выбери в штатной камере режим «Таймлапс» или «Гиперлапс», если он доступен на телефоне.") }

        root.addView(space(8))
        val row2 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        root.addView(row2)
        addCompactAction(row2, "ЛУНА / НОЧЬ", "Открой режимы основной камеры", 1f) { openStockCameraWithHint("Для Луны используй доступный телеобъектив и зум. Для ночной съёмки выбери «Ночь» или «Pro», если камера это предлагает.") }
        addCompactAction(row2, "PRO РЕЖИМ", "ISO и выдержка в камере телефона", 1f) { openStockCameraWithHint("Открой в штатной камере раздел «Ещё» → «Pro» (если он есть). Ручные ISO и выдержка зависят от модели телефона.") }

        root.addView(space(20))
        root.addView(label("ВОЗМОЖНОСТИ ТВОЕГО ТЕЛЕФОНА", 12f, violet, true))
        root.addView(space(8))
        capabilityText = label("Проверяем характеристики сенсора…", 13f, textMuted, false)
        capabilityText.setPadding(dp(15), dp(14), dp(15), dp(14))
        capabilityText.background = rounded(panel, 18)
        root.addView(capabilityText, matchWrap())

        root.addView(space(14))
        statusText = label("Готово к съёмке", 12f, textMuted, false)
        statusText.gravity = Gravity.CENTER
        root.addView(statusText, matchWrap())

        root.addView(space(20))
        val note = label(
            "S 26 Ultra Camera — независимое приложение. Это не официальный продукт Samsung. Оно не подменяет фото искусственными деталями. Максимальный зум, выдержка, ISO и режимы зависят от камеры и её прошивки.",
            10f, Color.rgb(119, 120, 137), false
        )
        root.addView(note)
    }

    private fun addAction(
        parent: LinearLayout,
        title: String,
        subtitle: String,
        primary: Boolean,
        action: () -> Unit
    ) {
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(17), dp(16), dp(17), dp(16))
            background = rounded(
                if (primary) Color.rgb(45, 39, 66) else panel,
                18,
                if (primary) violet else Color.rgb(48, 48, 62)
            )
            isClickable = true
            isFocusable = true
            setOnClickListener { action() }
        }
        card.addView(label(title, 14f, if (primary) Color.WHITE else textMain, true))
        card.addView(space(6))
        card.addView(label(subtitle, 11f, textMuted, false))
        parent.addView(card, matchWrap().apply {
            bottomMargin = dp(9)
        })
    }

    private fun addCompactAction(
        parent: LinearLayout,
        title: String,
        subtitle: String,
        weight: Float,
        action: () -> Unit
    ) {
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(13), dp(15), dp(13), dp(15))
            background = rounded(panel, 16, Color.rgb(48, 48, 62))
            isClickable = true
            isFocusable = true
            setOnClickListener { action() }
        }
        card.addView(label(title, 12f, textMain, true))
        card.addView(space(6))
        card.addView(label(subtitle, 10f, textMuted, false))
        parent.addView(card, LinearLayout.LayoutParams(0, dp(94), weight).apply {
            if (parent.childCount > 0) leftMargin = dp(6)
            rightMargin = dp(3)
        })
    }

    private fun openStockCamera() {
        try {
            val still = Intent(MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA)
            if (still.resolveActivity(packageManager) != null) {
                startActivity(still)
            } else {
                val fallback = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
                if (fallback.resolveActivity(packageManager) != null) startActivity(fallback)
                else status("На телефоне не найдено приложение камеры.")
            }
        } catch (_: Exception) {
            status("Не удалось открыть штатную камеру.")
        }
    }

    private fun captureFullResolutionPhoto() {
        try {
            val name = "S26Ultra_${timestamp()}.jpg"
            val values = ContentValues().apply {
                put(MediaStore.Images.Media.DISPLAY_NAME, name)
                put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/S 26 Ultra")
                put(MediaStore.Images.Media.IS_PENDING, 1)
            }
            val uri = contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
            if (uri == null) {
                status("Не удалось создать файл для фото.")
                return
            }
            photoUri = uri
            photoLauncher.launch(uri)
        } catch (e: Exception) {
            status("Ошибка запуска камеры: ${e.message ?: "неизвестная ошибка"}")
        }
    }

    private fun captureVideo() {
        try {
            val values = ContentValues().apply {
                put(MediaStore.Video.Media.DISPLAY_NAME, "S26Ultra_${timestamp()}.mp4")
                put(MediaStore.Video.Media.MIME_TYPE, "video/mp4")
                put(MediaStore.Video.Media.RELATIVE_PATH, Environment.DIRECTORY_MOVIES + "/S 26 Ultra")
                put(MediaStore.Video.Media.IS_PENDING, 1)
            }
            val uri = contentResolver.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, values)
            if (uri == null) {
                status("Не удалось создать файл для видео.")
                return
            }
            videoUri = uri
            val intent = Intent(MediaStore.ACTION_VIDEO_CAPTURE).apply {
                putExtra(MediaStore.EXTRA_OUTPUT, uri)
                putExtra(MediaStore.EXTRA_VIDEO_QUALITY, 1)
                clipData = ClipData.newRawUri("S 26 Ultra video", uri)
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
            }
            videoLauncher.launch(intent)
        } catch (e: Exception) {
            videoUri?.let { contentResolver.delete(it, null, null) }
            status("Не удалось запустить видеокамеру: ${e.message ?: "ошибка"}")
        }
    }

    private fun openVideoCamera(hint: String) {
        Toast.makeText(this, hint, Toast.LENGTH_LONG).show()
        try {
            val intent = Intent(MediaStore.INTENT_ACTION_VIDEO_CAMERA)
            if (intent.resolveActivity(packageManager) != null) startActivity(intent)
            else captureVideo()
        } catch (_: Exception) {
            captureVideo()
        }
    }

    private fun openStockCameraWithHint(hint: String) {
        Toast.makeText(this, hint, Toast.LENGTH_LONG).show()
        openStockCamera()
    }

    private fun refreshCapabilities() {
        try {
            val manager = getSystemService(CAMERA_SERVICE) as CameraManager
            val id = manager.cameraIdList.firstOrNull { cameraId ->
                manager.getCameraCharacteristics(cameraId)
                    .get(CameraCharacteristics.LENS_FACING) == CameraCharacteristics.LENS_FACING_BACK
            } ?: manager.cameraIdList.firstOrNull()

            if (id == null) {
                capabilityText.text = "Камеры не обнаружены."
                return
            }

            val c = manager.getCameraCharacteristics(id)
            val zoom = c.get(CameraCharacteristics.SCALER_AVAILABLE_MAX_DIGITAL_ZOOM) ?: 1f
            val exposure = c.get(CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE)
            val iso = c.get(CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE)
            val shutterMax = exposure?.upper
            val shutterText = shutterMax?.let { formatExposure(it) } ?: "нет данных"
            val isoText = iso?.let { "${it.lower}–${it.upper}" } ?: "нет данных"

            capabilityText.text =
                "Макс. цифровой зум сенсора: ${String.format(Locale.US, "%.1f", zoom)}×\n" +
                "Диапазон ISO сенсора: $isoText\n" +
                "Максимум выдержки в данных сенсора: $shutterText\n\n" +
                "Это характеристики оборудования, а не обещание, что штатная камера откроет каждую настройку. Для полного качества используй кнопку штатной камеры."
        } catch (_: Exception) {
            capabilityText.text = "Не удалось прочитать характеристики. Штатная камера телефона всё равно доступна по кнопке выше."
        }
    }

    private fun formatExposure(nanos: Long): String {
        if (nanos <= 0L) return "нет данных"
        val seconds = nanos / 1_000_000_000.0
        return if (seconds >= 1.0) {
            String.format(Locale.US, "%.1f с", seconds)
        } else {
            "1/${(1.0 / seconds).toInt().coerceAtLeast(1)} с"
        }
    }

    private fun timestamp(): String =
        SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())

    private fun status(message: String) {
        if (::statusText.isInitialized) statusText.text = message
        Toast.makeText(this, message, Toast.LENGTH_SHORT).show()
    }

    private fun label(value: String, size: Float, color: Int, bold: Boolean): TextView =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            typeface = if (bold) Typeface.create("sans-serif", Typeface.BOLD) else Typeface.create("sans-serif", Typeface.NORMAL)
            setLineSpacing(dp(2).toFloat(), 1.05f)
        }

    private fun pill(value: String, color: Int): TextView =
        label(value, 10f, color, true).apply {
            setPadding(dp(11), dp(8), dp(11), dp(8))
            background = rounded(Color.rgb(37, 34, 52), 30, Color.rgb(77, 68, 111))
        }

    private fun space(height: Int): View = View(this).apply {
        layoutParams = LinearLayout.LayoutParams(1, dp(height))
    }

    private fun rounded(color: Int, radius: Int, stroke: Int? = null): GradientDrawable =
        GradientDrawable().apply {
            setColor(color)
            cornerRadius = dp(radius).toFloat()
            stroke?.let { setStroke(dp(1), it) }
        }

    private fun matchWrap(): LinearLayout.LayoutParams =
        LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
