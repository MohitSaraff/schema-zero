package com.helios.schemazero.media

import android.content.Context
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton

enum class Haptic(val ms: Long, val amplitude: Int) {
    TICK(8, 60), PIN(18, 120), SUCCESS(28, 170), ERROR(45, 200), STAMP(70, 255),
}

@Singleton
class Haptics @Inject constructor(@ApplicationContext context: Context) {
    var enabled: Boolean = true

    @Suppress("DEPRECATION")
    private val vibrator: Vibrator? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        (context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as? VibratorManager)?.defaultVibrator
    } else {
        context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
    }

    @Suppress("DEPRECATION")
    fun perform(h: Haptic) {
        val v = vibrator ?: return
        if (!enabled || !v.hasVibrator()) return
        runCatching {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                v.vibrate(VibrationEffect.createOneShot(h.ms, if (v.hasAmplitudeControl()) h.amplitude else VibrationEffect.DEFAULT_AMPLITUDE))
            } else {
                v.vibrate(h.ms)
            }
        }
    }
}
