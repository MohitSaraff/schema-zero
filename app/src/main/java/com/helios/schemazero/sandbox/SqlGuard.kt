package com.helios.schemazero.sandbox

enum class StatementKind { SELECT, UPDATE, DELETE, BEGIN, COMMIT, ROLLBACK, DROP_TABLE, EXPLAIN, FORBIDDEN, EMPTY }

/** Lexical helpers that classify player SQL before it reaches SQLite. */
object SqlGuard {
    private val MUTATING = setOf(
        "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "REPLACE", "ATTACH", "DETACH",
        "PRAGMA", "VACUUM", "REINDEX", "ANALYZE", "BEGIN", "COMMIT", "ROLLBACK", "END", "SAVEPOINT", "RELEASE",
    )

    /** Replaces comments and string literals with spaces so keywords inside them are ignored. */
    fun strip(sql: String): String {
        val out = StringBuilder(sql.length)
        var i = 0
        while (i < sql.length) {
            val c = sql[i]
            when {
                c == '-' && sql.getOrNull(i + 1) == '-' -> {
                    while (i < sql.length && sql[i] != '\n') { out.append(' '); i++ }
                }
                c == '/' && sql.getOrNull(i + 1) == '*' -> {
                    val end = sql.indexOf("*/", i + 2).let { if (it < 0) sql.length else it + 2 }
                    repeat(end - i) { out.append(' ') }
                    i = end
                }
                c == '\'' || c == '"' -> {
                    out.append(c); i++
                    while (i < sql.length) {
                        if (sql[i] == c) {
                            if (sql.getOrNull(i + 1) == c) { out.append("  "); i += 2; continue }
                            break
                        }
                        out.append(' '); i++
                    }
                    if (i < sql.length) { out.append(c); i++ }
                }
                else -> { out.append(c); i++ }
            }
        }
        return out.toString()
    }

    /** Splits a script on top-level semicolons, ignoring those inside strings and comments. */
    fun split(sql: String): List<String> {
        val masked = strip(sql)
        val parts = mutableListOf<String>()
        var start = 0
        for (i in masked.indices) {
            if (masked[i] == ';') {
                parts += sql.substring(start, i)
                start = i + 1
            }
        }
        parts += sql.substring(start)
        return parts.map { it.trim() }.filter { strip(it).isNotBlank() }
    }

    fun tokens(stripped: String): List<String> =
        Regex("[A-Za-z_][A-Za-z0-9_]*").findAll(stripped).map { it.value }.toList()

    fun classify(statement: String): StatementKind {
        val words = tokens(strip(statement)).map { it.uppercase() }
        val first = words.firstOrNull() ?: return StatementKind.EMPTY
        return when (first) {
            "SELECT", "VALUES" -> if (words.none { it in MUTATING }) StatementKind.SELECT else StatementKind.FORBIDDEN
            "WITH" -> when {
                words.none { it in MUTATING } -> StatementKind.SELECT
                else -> StatementKind.FORBIDDEN
            }
            "EXPLAIN" -> if (words.drop(1).none { it in MUTATING }) StatementKind.EXPLAIN else StatementKind.FORBIDDEN
            "UPDATE" -> StatementKind.UPDATE
            "DELETE" -> StatementKind.DELETE
            "BEGIN" -> StatementKind.BEGIN
            "COMMIT", "END" -> StatementKind.COMMIT
            "ROLLBACK" -> StatementKind.ROLLBACK
            "DROP" -> if (words.getOrNull(1) == "TABLE") StatementKind.DROP_TABLE else StatementKind.FORBIDDEN
            else -> StatementKind.FORBIDDEN
        }
    }

    val StatementKind.isWrite: Boolean
        get() = this != StatementKind.SELECT && this != StatementKind.EXPLAIN && this != StatementKind.EMPTY

    /**
     * Caps every recursive CTE so a runaway recursion ends by itself: the bundled driver has no
     * interrupt, so an unbounded `WITH RECURSIVE` would otherwise spin a thread forever.
     */
    fun boundRecursion(statement: String, cap: Int = 100_000): String {
        val masked = strip(statement)
        if (!Regex("\\bWITH\\s+RECURSIVE\\b", RegexOption.IGNORE_CASE).containsMatchIn(masked)) return statement
        val inserts = mutableListOf<Int>()
        val asOpen = Regex("\\bAS\\s*(?:NOT\\s+MATERIALIZED\\s*|MATERIALIZED\\s*)?\\(", RegexOption.IGNORE_CASE)
        for (m in asOpen.findAll(masked)) {
            val open = m.range.last
            var depth = 0
            var close = -1
            for (i in open until masked.length) {
                if (masked[i] == '(') depth++
                if (masked[i] == ')') { depth--; if (depth == 0) { close = i; break } }
            }
            if (close < 0) continue
            val body = masked.substring(open + 1, close)
            var d = 0
            val top = StringBuilder()
            for (ch in body) {
                if (ch == '(') d++
                if (d == 0) top.append(ch)
                if (ch == ')') d--
            }
            val isRecursive = Regex("\\bUNION\\b", RegexOption.IGNORE_CASE).containsMatchIn(top)
            val hasLimit = Regex("\\bLIMIT\\b", RegexOption.IGNORE_CASE).containsMatchIn(top)
            if (isRecursive && !hasLimit) inserts += close
        }
        if (inserts.isEmpty()) return statement
        val sb = StringBuilder(statement)
        for (pos in inserts.sortedDescending()) sb.insert(pos, " LIMIT $cap")
        return sb.toString()
    }
}
