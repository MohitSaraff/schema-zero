package com.helios.schemazero.media

import android.content.Context
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

@Serializable
data class Caption(val startMs: Long, val endMs: Long, val text: String)

@Serializable
data class CutsceneInfo(val id: String, val title: String, val durationMs: Long, val captions: List<Caption> = emptyList()) {
    fun captionAt(positionMs: Long): String? = captions.firstOrNull { positionMs in it.startMs until it.endMs }?.text
}

object Cutscenes {
    /** Story order, used by the Archives shelf. */
    val ALL = listOf(
        "cutscene_prologue", "cutscene_act2_swarm", "cutscene_aura_betrayal", "cutscene_act4_singularity",
        "cutscene_ending_clean", "cutscene_ending_scorched", "cutscene_ending_sleeper",
    )
    private val json = Json { ignoreUnknownKeys = true }

    fun parse(text: String): CutsceneInfo = json.decodeFromString(CutsceneInfo.serializer(), text)

    fun load(context: Context, id: String): CutsceneInfo =
        parse(context.assets.open("cutscenes/$id.json").bufferedReader().use { it.readText() })

    fun rawRes(context: Context, id: String): Int = context.resources.getIdentifier(id, "raw", context.packageName)
}
