package com.helios.schemazero.sandbox

import androidx.sqlite.SQLiteConnection
import androidx.sqlite.driver.bundled.BundledSQLiteDriver
import androidx.sqlite.driver.bundled.SQLITE_OPEN_READONLY
import androidx.sqlite.driver.bundled.SQLITE_OPEN_READWRITE
import com.helios.schemazero.sandbox.SqlGuard.isWrite
import java.io.Closeable
import java.util.concurrent.Callable
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException
import java.util.concurrent.atomic.AtomicBoolean

enum class BlockReason { NONE, READ_ONLY, FORBIDDEN, LOCKED_TABLE, REVOKED_TABLE, TIMEOUT, RUNAWAY, SQL_ERROR }

data class QueryOutcome(
    val columns: List<String> = emptyList(),
    /** At most [SqlSandboxEngine.MAX_ROWS_KEPT] rows; [totalRows] is the real count. */
    val rows: List<List<String?>> = emptyList(),
    val totalRows: Int = 0,
    val elapsedMs: Long = 0,
    val error: String? = null,
    val block: BlockReason = BlockReason.NONE,
    val message: String = "",
    val noise: NoiseAssessment = NoiseAssessment(0),
    val tablesTouched: Set<String> = emptySet(),
    val wrote: Boolean = false,
) {
    val ok: Boolean get() = error == null
}

/**
 * Runs player SQL against the sandboxed incident database only (never the Room save DB).
 * Blocking: call from Dispatchers.IO.
 */
class SqlSandboxEngine(
    private val dbPath: String,
    private val manifest: CaseManifest,
    unlocked: Set<String> = manifest.unlockedTables(emptySet()),
) : Closeable {

    private val driver = BundledSQLiteDriver()
    private val writeMode = manifest.writeMode
    private var conn: SQLiteConnection = open()
    private val worker = Executors.newCachedThreadPool { r -> Thread(r, "sql-sandbox").apply { isDaemon = true } }
    private val tableRows: Map<String, Int> = manifest.tables.associate { it.name to it.rows }

    @Volatile var unlockedTables: Set<String> = unlocked
    val inTransaction: Boolean get() = conn.inTransaction()

    private fun open(): SQLiteConnection =
        driver.open(dbPath, if (writeMode) SQLITE_OPEN_READWRITE else SQLITE_OPEN_READONLY)

    fun execute(sql: String, timeoutMs: Long = TIMEOUT_MS): QueryOutcome {
        val statements = SqlGuard.split(sql)
        if (statements.isEmpty()) return fail(BlockReason.SQL_ERROR, "Nothing to run.")
        val touched = mutableSetOf<String>()
        for (st in statements) {
            val kind = SqlGuard.classify(st)
            if (kind == StatementKind.FORBIDDEN) {
                return fail(if (writeMode) BlockReason.FORBIDDEN else BlockReason.READ_ONLY,
                    if (writeMode) "Only SELECT, UPDATE, DELETE, DROP TABLE and transaction control are permitted."
                    else "READ-ONLY CLEARANCE: this statement would modify the database.")
            }
            if (kind.isWrite && !writeMode) {
                return fail(BlockReason.READ_ONLY, "READ-ONLY CLEARANCE: ${kind.name.replace('_', ' ')} is blocked until Act 4.")
            }
            val words = SqlGuard.tokens(SqlGuard.strip(st)).map { it.lowercase() }.toSet()
            manifest.revokedTables.firstOrNull { it.lowercase() in words }?.let {
                return fail(BlockReason.REVOKED_TABLE, "ACCESS REVOKED: $it", setOf(it))
            }
            for (t in manifest.tables) {
                if (t.name.lowercase() in words) {
                    if (t.name !in unlockedTables) {
                        return fail(BlockReason.LOCKED_TABLE, "CLEARANCE REQUIRED (${t.clearance}): ${t.name} is locked.", setOf(t.name))
                    }
                    touched += t.name
                }
            }
            if ("sqlite_master" in words || "sqlite_schema" in words) {
                return fail(BlockReason.FORBIDDEN, "System catalog is not available at your clearance.")
            }
        }

        var noise = NoiseAssessment(0)
        for (st in statements) {
            val kind = SqlGuard.classify(st)
            if (kind != StatementKind.SELECT && kind != StatementKind.UPDATE && kind != StatementKind.DELETE) continue
            val plan = try { explain(st) } catch (e: Exception) {
                return fail(BlockReason.SQL_ERROR, clean(e.message), touched)
            }
            val a = QueryNoiseAnalyzer.assess(st, plan, tableRows)
            if (a.estimatedWork > QueryNoiseAnalyzer.RUNAWAY_WORK) {
                return fail(BlockReason.RUNAWAY, "Query aborted: runaway join. Add an ON or WHERE condition.", touched)
                    .copy(noise = a.copy(delta = 25))
            }
            if (a.delta > noise.delta) noise = a
        }

        val cancelled = AtomicBoolean(false)
        val started = System.nanoTime()
        val usedConn = conn
        val future = worker.submit(Callable { run(usedConn, statements, cancelled) })
        return try {
            future.get(timeoutMs, TimeUnit.MILLISECONDS)
                .copy(elapsedMs = (System.nanoTime() - started) / 1_000_000, noise = noise, tablesTouched = touched)
        } catch (e: TimeoutException) {
            cancelled.set(true)
            // The stuck statement keeps the old connection; hand the player a fresh one.
            conn = open()
            worker.submit { runCatching { future.get() }; runCatching { usedConn.close() } }
            fail(BlockReason.TIMEOUT, "Query aborted after ${timeoutMs / 1000.0}s. Narrow it with WHERE or LIMIT.", touched)
                .copy(noise = NoiseAssessment(15, "Runaway query"), elapsedMs = timeoutMs)
        } catch (e: Exception) {
            fail(BlockReason.SQL_ERROR, clean((e.cause ?: e).message), touched)
        }
    }

    private fun run(c: SQLiteConnection, statements: List<String>, cancelled: AtomicBoolean): QueryOutcome {
        var out = QueryOutcome(message = "OK")
        var wrote = false
        for (raw in statements) {
            val kind = SqlGuard.classify(raw)
            val st = c.prepare(SqlGuard.boundRecursion(raw))
            try {
                val n = st.getColumnCount()
                if (n == 0) {
                    st.step()
                    if (kind.isWrite) wrote = true
                    val changed = if (kind == StatementKind.UPDATE || kind == StatementKind.DELETE) scalarOn(c, "SELECT changes()") else null
                    out = QueryOutcome(message = when (kind) {
                        StatementKind.BEGIN -> "TRANSACTION OPEN. Nothing is permanent until COMMIT."
                        StatementKind.COMMIT -> "COMMITTED."
                        StatementKind.ROLLBACK -> "ROLLED BACK. No changes kept."
                        StatementKind.DROP_TABLE -> "TABLE DROPPED."
                        else -> "$changed row(s) changed."
                    })
                } else {
                    val cols = (0 until n).map { st.getColumnName(it) }
                    val rows = ArrayList<List<String?>>()
                    var total = 0
                    while (st.step()) {
                        if (cancelled.get()) throw InterruptedException("cancelled")
                        if (total < MAX_ROWS_KEPT) rows += (0 until n).map { if (st.isNull(it)) null else st.getText(it) }
                        total++
                    }
                    out = QueryOutcome(columns = cols, rows = rows, totalRows = total)
                }
            } finally {
                st.close()
            }
        }
        return out.copy(wrote = wrote)
    }

    private fun explain(statement: String): List<String> {
        val st = conn.prepare("EXPLAIN QUERY PLAN $statement")
        try {
            val lines = mutableListOf<String>()
            while (st.step()) lines += st.getText(3)
            return lines
        } finally {
            st.close()
        }
    }

    private fun scalarOn(c: SQLiteConnection, sql: String): Long? {
        val st = c.prepare(sql)
        try {
            return if (st.step() && !st.isNull(0)) st.getLong(0) else null
        } finally {
            st.close()
        }
    }

    /** Privileged read used by the game itself (finale checks). Returns null on SQL error. */
    fun scalar(sql: String): Long? = try { scalarOn(conn, sql) } catch (e: Exception) { null }

    /** Privileged write used by the game itself (ending aftermath). */
    fun runPrivileged(sql: String) {
        for (s in SqlGuard.split(sql)) conn.prepare(s).use { it.step() }
    }

    private fun check(c: StateCheck): Boolean {
        val v = try { scalarOn(conn, c.sql) } catch (e: Exception) { return c.errorMeans } ?: return c.errorMeans
        return when (c.op) { "lt" -> v < c.value; "gt" -> v > c.value; else -> v == c.value }
    }

    /** Resolves the Mission 12 ending from the committed database state. */
    fun resolveFinale(): FinaleResult {
        val finale = manifest.finale ?: return FinaleResult.NotReady("This incident has no kill switch.")
        if (inTransaction) return FinaleResult.NotReady("A transaction is still open. COMMIT or ROLLBACK first.")
        for (e in finale.endings) {
            val results = e.`when`.map { check(it) }
            val hit = if (e.mode == "any") results.any { it } else results.all { it }
            if (e.id != "scorched" && check(finale.incomplete)) return FinaleResult.NotReady(finale.incomplete.message)
            if (hit) {
                e.aftermathSql?.let { runCatching { runPrivileged(it) } }
                return FinaleResult.Resolved(e)
            }
        }
        return FinaleResult.NotReady("Containment is not complete.")
    }

    private fun fail(reason: BlockReason, msg: String, touched: Set<String> = emptySet()) =
        QueryOutcome(error = msg, block = reason, tablesTouched = touched)

    private fun clean(m: String?): String =
        (m ?: "SQL error").substringAfter("Error code: ").replace(Regex("^\\d+,\\s*message:\\s*"), "").trim()

    override fun close() {
        runCatching { conn.close() }
        worker.shutdown()
    }

    companion object {
        const val TIMEOUT_MS = 2000L
        const val MAX_ROWS_KEPT = 5000
        const val PAGE_SIZE = 200
    }
}

sealed interface FinaleResult {
    data class NotReady(val message: String) : FinaleResult
    data class Resolved(val ending: Ending) : FinaleResult
}
