package com.helios.schemazero.sandbox

import kotlin.math.abs

data class Verdict(val passed: Boolean, val reason: String = "")

/**
 * Judges a result set by what it contains, never by the SQL text that produced it.
 * Mirrors `validate()` in scripts/casekit.py.
 */
object CheckpointValidator {

    fun validate(rule: ValidationRule, rows: List<List<String?>>, totalRows: Int = rows.size): Verdict {
        if (rule.anyOf.isNotEmpty()) {
            var first: Verdict? = null
            for (sub in rule.anyOf) {
                val v = validate(sub, rows, totalRows)
                if (v.passed) return v
                if (first == null) first = v
            }
            return first ?: Verdict(false, "No rule matched.")
        }
        if (totalRows < rule.minRows) {
            return Verdict(false, if (totalRows == 0) "The result is empty." else "Too few rows: expected at least ${rule.minRows}.")
        }
        rule.rowCount?.let {
            if (totalRows != it) return Verdict(false, "Expected exactly $it rows, got $totalRows.")
        }
        rule.maxRows?.let {
            if (totalRows > it) return Verdict(false, "Too broad: $totalRows rows. Narrow it to $it or fewer.")
        }
        val cells = rows.asSequence().flatten()
        for (want in rule.contains) {
            if (cells.none { matches(it, want) }) return Verdict(false, "The key evidence is not in this result yet.")
        }
        for (want in rule.containsText) {
            val w = norm(want)
            if (cells.none { norm(it).contains(w) }) return Verdict(false, "The key evidence is not in this result yet.")
        }
        for (bad in rule.notContains) {
            if (cells.any { matches(it, bad) }) return Verdict(false, "This result still includes rows that must be excluded.")
        }
        for (spec in rule.numeric) {
            val hit = cells.any { c -> c?.trim()?.toDoubleOrNull()?.let { abs(it - spec.value) <= spec.tolerance + 1e-9 } == true }
            if (!hit) return Verdict(false, "The figure that proves it is not in this result yet.")
        }
        if (rule.firstRowContains.isNotEmpty()) {
            val first = rows.firstOrNull().orEmpty()
            if (!rule.firstRowContains.all { w -> first.any { matches(it, w) } }) {
                return Verdict(false, "The culprit should be the first row. Check your ordering.")
            }
        }
        return Verdict(true)
    }

    fun matches(cell: String?, wanted: String): Boolean {
        if (norm(cell) == norm(wanted)) return true
        val a = cell?.trim()?.toDoubleOrNull() ?: return false
        val b = wanted.trim().toDoubleOrNull() ?: return false
        return abs(a - b) < 1e-9
    }

    private fun norm(v: String?): String = v?.trim()?.lowercase().orEmpty()
}
