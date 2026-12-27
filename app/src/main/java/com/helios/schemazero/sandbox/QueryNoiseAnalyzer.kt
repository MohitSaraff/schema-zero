package com.helios.schemazero.sandbox

data class NoiseAssessment(val delta: Int, val reason: String = "", val estimatedWork: Double = 0.0)

/**
 * Reads SQLite's `EXPLAIN QUERY PLAN` output and decides how loud a query was.
 * Sloppy unfiltered full-table scans raise the Detection Meter; targeted queries do not.
 */
object QueryNoiseAnalyzer {
    const val BIG_TABLE = 500
    const val RUNAWAY_WORK = 30_000_000.0

    private val AGGREGATE = Regex("\\b(GROUP\\s+BY|COUNT|SUM|AVG|MIN|MAX)\\b", RegexOption.IGNORE_CASE)

    fun assess(sql: String, plan: List<String>, tableRows: Map<String, Int>): NoiseAssessment {
        val masked = SqlGuard.strip(sql)
        val scanned = plan.filter { it.trimStart().startsWith("SCAN") }
            .mapNotNull { resolve(it, masked, tableRows) }
        val big = scanned.filter { (tableRows[it] ?: 0) >= BIG_TABLE }
        val searches = plan.count { it.trimStart().startsWith("SEARCH") }
        // nested-loop work: every SCAN multiplies, a SEARCH is an index probe
        val work = scanned.fold(1.0) { acc, t -> acc * (tableRows[t] ?: 1).coerceAtLeast(1) }

        val hasWhere = Regex("\\bWHERE\\b", RegexOption.IGNORE_CASE).containsMatchIn(masked)
        val hasOn = Regex("\\b(ON|USING)\\b", RegexOption.IGNORE_CASE).containsMatchIn(masked)
        val hasLimit = Regex("\\bLIMIT\\b", RegexOption.IGNORE_CASE).containsMatchIn(masked)
        val hasAggregate = AGGREGATE.containsMatchIn(masked)

        return when {
            big.size >= 2 && searches == 0 && !hasWhere && !hasOn ->
                NoiseAssessment(25, "Cartesian join across ${big.distinct().joinToString(" × ")}", work)
            big.isNotEmpty() && !hasWhere && !hasLimit && !hasAggregate ->
                NoiseAssessment(12, "Unfiltered full-table SCAN of ${big.first()}", work)
            big.isNotEmpty() && !hasWhere && hasLimit && !hasAggregate -> NoiseAssessment(2, "Unfiltered read of ${big.first()}", work)
            else -> NoiseAssessment(0, "", work)
        }
    }

    /** Plan lines name the alias, not the table ("SCAN l"), so map it back through the SQL text. */
    private fun resolve(line: String, maskedSql: String, tableRows: Map<String, Int>): String? {
        val name = line.trim().removePrefix("SCAN").trim().removePrefix("TABLE").trim()
            .split(' ', '(').firstOrNull()?.trim().orEmpty()
        if (name.isEmpty() || name.equals("CONSTANT", true)) return null
        tableRows.keys.firstOrNull { it.equals(name, true) }?.let { return it }
        val alias = Regex("\\b([A-Za-z_][A-Za-z0-9_]*)\\s+(?:AS\\s+)?${Regex.escape(name)}\\b", RegexOption.IGNORE_CASE)
        for (m in alias.findAll(maskedSql)) {
            tableRows.keys.firstOrNull { it.equals(m.groupValues[1], true) }?.let { return it }
        }
        return null // a CTE or subquery, not a base table
    }
}
