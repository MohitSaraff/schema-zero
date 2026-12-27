package com.helios.schemazero.media

import android.content.Context
import android.media.AudioAttributes
import android.media.SoundPool
import android.net.Uri
import androidx.media3.common.MediaItem
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import com.helios.schemazero.R
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton

enum class Sfx(val res: Int) {
    TYPEWRITER_TICK(R.raw.sfx_typewriter_tick),
    QUERY_RUN(R.raw.sfx_query_run),
    CHECKPOINT_PASS(R.raw.sfx_checkpoint_pass),
    ERROR_THUD(R.raw.sfx_error_thud),
    PAPER_PIN(R.raw.sfx_paper_pin),
    THREAD_SNAP(R.raw.sfx_thread_snap),
    STAMP_SLAM(R.raw.sfx_stamp_slam),
    CLEARANCE_UNLOCK(R.raw.sfx_clearance_unlock),
    COMMS_PING(R.raw.sfx_comms_ping),
    GLITCH_BURST(R.raw.sfx_glitch_burst),
}

enum class Bgm(val res: Int) {
    NIGHT_SHIFT(R.raw.bgm_night_shift),
    DEEP_TRACE(R.raw.bgm_deep_trace),
    SINGULARITY_90(R.raw.bgm_singularity_90);

    companion object {
        fun forAct(act: Int): Bgm = when (act) { 1 -> NIGHT_SHIFT; 4 -> SINGULARITY_90; else -> DEEP_TRACE }
    }
}

/** SoundPool for zero-latency tactile SFX, ExoPlayer for the seamless ambient loops. */
@Singleton
class AudioManager @Inject constructor(@ApplicationContext private val context: Context) {

    private val pool: SoundPool = SoundPool.Builder().setMaxStreams(6).setAudioAttributes(
        AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()
    ).build()
    private val ids: Map<Sfx, Int> = Sfx.entries.associateWith { pool.load(context, it.res, 1) }

    private var player: ExoPlayer? = null
    private var current: Bgm? = null
    private var wanted: Bgm? = null
    private var ducked = false

    var sfxVolume: Float = 0.8f
    var musicVolume: Float = 0.5f
        set(value) {
            field = value
            applyMusicVolume()
        }

    fun play(sfx: Sfx, gain: Float = 1f) {
        val v = (sfxVolume * gain).coerceIn(0f, 1f)
        if (v > 0f) ids[sfx]?.let { pool.play(it, v, v, 1, 0, 1f) }
    }

    /** Must be called on the main thread. */
    fun playMusic(bgm: Bgm) {
        wanted = bgm
        if (current == bgm && player != null) {
            player?.play()
            return
        }
        val p = player ?: ExoPlayer.Builder(context).build().also {
            it.repeatMode = Player.REPEAT_MODE_ONE
            player = it
        }
        p.setMediaItem(MediaItem.fromUri(Uri.parse("android.resource://${context.packageName}/${bgm.res}")))
        p.prepare()
        current = bgm
        applyMusicVolume()
        p.play()
    }

    /** Silence the loop while a cutscene plays its own soundtrack. */
    fun duck(on: Boolean) {
        ducked = on
        applyMusicVolume()
    }

    fun pauseMusic() { player?.pause() }

    fun resumeMusic() { if (wanted != null) player?.play() }

    fun stopMusic() {
        wanted = null
        current = null
        player?.stop()
    }

    private fun applyMusicVolume() {
        player?.volume = if (ducked) 0f else musicVolume.coerceIn(0f, 1f)
    }
}
