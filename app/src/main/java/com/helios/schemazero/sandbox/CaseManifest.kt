package com.helios.schemazero.sandbox

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

@Serializable
data class CaseManifest(
    val id: String,
    val database: String,
    val number: Int,
    val act: Int,
    val title: String,
    val hook: String,
    val sqlBadge: String,
    val totalRows: Int = 0,
    val writeMode: Boolean = false,
    val introCutscene: String? = null,
    val outroCutscene: String? = null,
    val revokedTables: List<String> = emptyList(),
    val tables: List<CaseTable> = emptyList(),
    val briefing: Briefing,
    val dossier: Dossier,
    val checkpoints: List<Checkpoint> = emptyList(),
    val tutorials: List<Tutorial> = emptyList(),
    val comms: List<CommsTrigger> = emptyList(),
    val accusation: Accusation? = null,
    val finale: Finale? = null,
    val debrief: Debrief,
) {
    /** Tables readable once [completed] checkpoints are verified. */
    fun unlockedTables(completed: Set<String>): Set<String> =
        tables.filter { it.unlockAfter == null || it.unlockAfter in completed }
            .map { it.name }.toSet() - revokedTables.toSet()

    companion object {
        val json = Json { ignoreUnknownKeys = true; isLenient = true }
        fun parse(text: String): CaseManifest = json.decodeFromString(serializer(), text)
    }
}

@Serializable
data class CaseTable(
    val name: String,
    val clearance: String = "L1_READ",
    val unlockAfter: String? = null,
    val note: String = "",
    val rows: Int = 0,
    val columns: List<CaseColumn> = emptyList(),
)

@Serializable
data class CaseColumn(val name: String, val type: String = "TEXT")

@Serializable
data class Briefing(val subtitle: String, val stamp: String, val beats: List<BriefingBeat>)

@Serializable
data class BriefingBeat(
    val speaker: String,
    val portrait: String,
    val text: String,
    val diagram: BriefingDiagram? = null,
)

@Serializable
data class BriefingDiagram(
    val note: String,
    val sql: String,
    val columns: List<String>,
    val rows: List<List<String>>,
    val highlightRow: Int = -1,
    val caption: String = "",
)

@Serializable
data class Dossier(val summary: String, val facts: List<String> = emptyList())

@Serializable
data class Checkpoint(
    val id: String,
    val title: String,
    val goal: String,
    val expectedShape: List<String> = emptyList(),
    val validation: ValidationRule,
    val canonicalSql: String,
    val hints: List<String> = emptyList(),
    val unlocksTables: List<String> = emptyList(),
    val failHint: String = "",
)

@Serializable
data class ValidationRule(
    val minRows: Int = 1,
    val maxRows: Int? = null,
    val rowCount: Int? = null,
    val contains: List<String> = emptyList(),
    val containsText: List<String> = emptyList(),
    val notContains: List<String> = emptyList(),
    val numeric: List<NumericSpec> = emptyList(),
    val firstRowContains: List<String> = emptyList(),
    val anyOf: List<ValidationRule> = emptyList(),
)

@Serializable
data class NumericSpec(val value: Double, val tolerance: Double = 0.0)

@Serializable
data class Tutorial(val checkpoint: String, val steps: List<TutorialStep>)

@Serializable
data class TutorialStep(val text: String, val ghostSql: String = "", val circle: String = "")

@Serializable
data class CommsTrigger(val `when`: TriggerCondition, val sender: String, val portrait: String, val message: String)

/** type: case_start | checkpoint | result_contains | table_queried | noise_above | write_blocked */
@Serializable
data class TriggerCondition(val type: String, val value: String = "")

@Serializable
data class Accusation(
    val prompt: String,
    val culprit: String,
    val decoys: List<String> = emptyList(),
    val evidenceValue: String,
    val requiredThreads: Int = 0,
)

@Serializable
data class Debrief(val stamp: String, val badge: String, val text: String)

@Serializable
data class Finale(
    val prompt: String,
    val incomplete: StateCheck,
    val endings: List<Ending>,
    val solutions: Map<String, String> = emptyMap(),
)

@Serializable
data class StateCheck(
    val sql: String,
    val op: String,
    val value: Long,
    val errorMeans: Boolean = false,
    val message: String = "",
)

@Serializable
data class Ending(
    val id: String,
    val title: String,
    val cutscene: String,
    val stamp: String,
    val mode: String = "all",
    val `when`: List<StateCheck> = emptyList(),
    val text: String = "",
    val aftermathSql: String? = null,
)
