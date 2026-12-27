package com.helios.schemazero

import com.helios.schemazero.media.Cutscenes
import com.helios.schemazero.sandbox.TestCases
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** No placeholder or missing media: everything the manifests reference must be bundled. */
class MediaAssetsTest {
    private val main = listOf("src/main", "app/src/main").map { File(it) }.first { it.isDirectory }
    private fun res(dir: String, name: String, ext: String) = File(main, "res/$dir/$name.$ext")

    @Test
    fun everyReferencedPortraitAndCutsceneIsBundled() {
        val cutscenes = mutableSetOf<String>()
        for (n in 1..12) {
            val m = TestCases.manifest(n)
            (m.briefing.beats.map { it.portrait } + m.comms.map { it.portrait }).forEach {
                assertTrue("${m.id}: $it", res("drawable-nodpi", it, "webp").isFile)
            }
            listOfNotNull(m.introCutscene, m.outroCutscene).forEach { cutscenes += it }
            m.finale?.endings?.forEach { cutscenes += it.cutscene }
        }
        assertEquals(Cutscenes.ALL.toSet(), cutscenes)
        var videoBytes = 0L
        for (id in Cutscenes.ALL) {
            val mp4 = res("raw", id, "mp4")
            assertTrue(id, mp4.isFile)
            videoBytes += mp4.length()
            val info = Cutscenes.parse(File(main, "assets/cutscenes/$id.json").readText())
            assertEquals(id, info.id)
            assertTrue(info.durationMs in 10_000..15_000)
            assertTrue(info.captions.isNotEmpty() && info.captions.all { it.endMs <= info.durationMs && it.startMs < it.endMs })
        }
        assertTrue("bundled video is ${videoBytes / 1024} KB", videoBytes < 8L * 1024 * 1024)
    }

    @Test
    fun allGeneratedArtAndAudioExists() {
        val portraits = listOf("aura" to listOf("calm", "thinking", "glitch", "rogue"), "maya" to listOf("neutral", "alert", "stressed", "relieved"),
            "marcus" to listOf("neutral", "skeptical", "urgent", "approved"), "leviathan" to listOf("dormant", "waking", "breach", "contained"))
        portraits.forEach { (who, moods) -> moods.forEach { assertTrue(res("drawable-nodpi", "portrait_${who}_$it", "webp").isFile) } }
        listOf("stamp_agent_isolated", "stamp_clearance_granted", "stamp_tamper_detected", "stamp_access_revoked", "stamp_case_closed",
            "crest_helios_ai", "badge_l1_read", "badge_l2_audit", "badge_l3_kernel").forEach { assertTrue(it, res("drawable-nodpi", it, "webp").isFile) }
        val vectors = File(main, "res/drawable").list()!!.toSet()
        assertEquals(24, vectors.count { it.startsWith("ic_") && !it.startsWith("ic_launcher") })
        listOf("torn_edge_top", "torn_edge_bottom", "tape_1", "tape_2", "tape_3", "ink_circle_red", "ink_arrow_red").forEach { assertTrue(it, "$it.xml" in vectors) }
        val raw = File(main, "res/raw").list()!!.toSet()
        assertEquals(10, raw.count { it.startsWith("sfx_") && it.endsWith(".ogg") })
        assertEquals(setOf("bgm_night_shift.ogg", "bgm_deep_trace.ogg", "bgm_singularity_90.ogg"), raw.filter { it.startsWith("bgm_") }.toSet())
    }
}
