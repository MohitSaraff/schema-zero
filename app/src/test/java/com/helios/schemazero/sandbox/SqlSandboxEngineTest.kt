package com.helios.schemazero.sandbox

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SqlSandboxEngineTest {

    private val mutations = listOf(
        "DROP TABLE %s", "DELETE FROM %s", "UPDATE %s SET rowid = rowid", "INSERT INTO %s DEFAULT VALUES",
        "ALTER TABLE %s RENAME TO x", "ATTACH DATABASE 'x.db' AS x", "PRAGMA writable_schema = 1",
        "CREATE TABLE zz (a)", "SELECT 1; DROP TABLE %s", "WITH d AS (SELECT 1) DELETE FROM %s",
        "BEGIN TRANSACTION", "VACUUM",
    )

    @Test
    fun actsOneToThreeAreReadOnly() {
        for (n in 1..11) {
            val m = TestCases.manifest(n)
            val table = m.tables.first { it.unlockAfter == null && it.name !in m.revokedTables }
            TestCases.engine(n).use { engine ->
                val before = engine.scalar("SELECT COUNT(*) FROM ${table.name}")
                for (sql in mutations) {
                    val out = engine.execute(sql.format(table.name))
                    assertFalse("${m.id}: '$sql' must be blocked", out.ok)
                    assertEquals("${m.id}: '$sql'", BlockReason.READ_ONLY, out.block)
                }
                assertEquals(before, engine.scalar("SELECT COUNT(*) FROM ${table.name}"))
                assertEquals(table.rows.toLong(), before)
            }
        }
    }

    @Test
    fun keywordsInsideStringsAndCommentsAreNotMutations() {
        TestCases.engine(1).use { engine ->
            val out = engine.execute("SELECT 'DROP TABLE x; DELETE' AS s -- UPDATE nothing\nFROM gpu_jobs LIMIT 1")
            assertTrue(out.error, out.ok)
            assertEquals(1, out.totalRows)
        }
    }

    @Test
    fun pagingKeepsRealRowCountAndTiming() {
        TestCases.engine(1).use { engine ->
            val out = engine.execute("SELECT * FROM gpu_jobs")
            assertEquals(2400, out.totalRows)
            assertEquals(2400, out.rows.size)
            assertEquals(8, out.columns.size)
            assertTrue(out.elapsedMs >= 0)
            assertTrue(SqlSandboxEngine.PAGE_SIZE == 200)
        }
    }

    @Test
    fun sloppyScansRaiseNoiseAndTargetedQueriesDoNot() {
        TestCases.engine(1).use { engine ->
            assertEquals(12, engine.execute("SELECT * FROM gpu_jobs").noise.delta)
            assertEquals(0, engine.execute("SELECT * FROM gpu_jobs WHERE gpu_pct > 90").noise.delta)
            assertEquals(0, engine.execute("SELECT cluster, COUNT(*) FROM gpu_jobs GROUP BY cluster").noise.delta)
            assertEquals(2, engine.execute("SELECT * FROM gpu_jobs LIMIT 10").noise.delta)
            assertEquals(0, engine.execute("SELECT * FROM gpu_jobs WHERE job_id = 'JOB-88213'").noise.delta)
            // small tables are never loud
            assertEquals(0, engine.execute("SELECT * FROM system_errors").noise.delta)
        }
    }

    @Test
    fun cartesianJoinIsStoppedBeforeItRuns() {
        TestCases.engine(2, allTables = true).use { engine ->
            val started = System.currentTimeMillis()
            val out = engine.execute("SELECT COUNT(*) FROM login_events, badge_swipes, transfer_approvals, employees")
            assertEquals(BlockReason.RUNAWAY, out.block)
            assertEquals(25, out.noise.delta)
            assertTrue(System.currentTimeMillis() - started < 2500)
            // a two-table cartesian join is allowed to run but is loud
            val loud = engine.execute("SELECT COUNT(*) FROM login_events, badge_swipes")
            assertTrue(loud.error, loud.ok)
            assertEquals(25, loud.noise.delta)
        }
    }

    @Test
    fun runawayRecursionCannotHang() {
        TestCases.engine(11, allTables = true).use { engine ->
            val started = System.currentTimeMillis()
            val out = engine.execute("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT COUNT(*) FROM c")
            assertTrue("returned in ${System.currentTimeMillis() - started}ms", System.currentTimeMillis() - started < 4000)
            if (out.ok) assertEquals("100000", out.rows[0][0]) else assertEquals(BlockReason.TIMEOUT, out.block)
            // engine is still usable afterwards
            assertTrue(engine.execute("SELECT COUNT(*) FROM sub_coordinators").ok)
        }
    }

    @Test
    fun slowQueryTimesOutAndEngineRecovers() {
        TestCases.engine(11, allTables = true).use { engine ->
            val out = engine.execute(
                "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c LIMIT 50000000) SELECT x FROM c", timeoutMs = 300)
            assertEquals(BlockReason.TIMEOUT, out.block)
            assertTrue(out.noise.delta > 0)
            val next = engine.execute("SELECT alias FROM sub_coordinators ORDER BY alias")
            assertTrue(next.error, next.ok)
            assertEquals(3, next.totalRows)
        }
    }

    @Test
    fun sqlErrorsAreReportedNotThrown() {
        TestCases.engine(1).use { engine ->
            val out = engine.execute("SELEC job_id FROM gpu_jobs")
            assertFalse(out.ok)
            assertNotNull(out.error)
            assertEquals(BlockReason.SQL_ERROR, engine.execute("SELECT nope FROM gpu_jobs").block)
        }
    }

    @Test
    fun missionTwelveTransactionsBranchToThreeEndings() {
        val m = TestCases.manifest(12)
        assertTrue(m.writeMode)
        val finale = m.finale!!
        TestCases.engine(12).use { engine ->
            assertTrue(engine.resolveFinale() is FinaleResult.NotReady)
        }
        for ((ending, sql) in finale.solutions) {
            TestCases.engine(12).use { engine ->
                val out = engine.execute(sql)
                assertTrue("$ending: ${out.error}", out.ok)
                assertTrue(out.wrote)
                val r = engine.resolveFinale()
                assertTrue("$ending resolved: $r", r is FinaleResult.Resolved)
                assertEquals(ending, (r as FinaleResult.Resolved).ending.id)
                if (ending == "sleeper") {
                    assertEquals(1L, engine.scalar("SELECT COUNT(*) FROM agents WHERE name = 'LEVIATHAN_V2' AND status = 'ACTIVE'"))
                }
            }
        }
    }

    @Test
    fun rollbackLeavesNothingAndOpenTransactionBlocksKillSwitch() {
        TestCases.engine(12).use { engine ->
            assertTrue(engine.execute("BEGIN TRANSACTION").ok)
            assertTrue(engine.inTransaction)
            val upd = engine.execute("UPDATE agents SET status = 'QUARANTINED' WHERE root_pid = 214 OR agent_id = 'AG-0399'")
            assertTrue(upd.error, upd.ok)
            assertEquals("312 row(s) changed.", upd.message)
            assertEquals(0L, engine.scalar("SELECT COUNT(*) FROM agents WHERE root_pid = 214 AND status = 'ACTIVE'"))
            val pending = engine.resolveFinale()
            assertTrue(pending is FinaleResult.NotReady && pending.message.contains("COMMIT"))
            assertTrue(engine.execute("ROLLBACK").ok)
            assertFalse(engine.inTransaction)
            assertEquals(311L, engine.scalar("SELECT COUNT(*) FROM agents WHERE root_pid = 214 AND status = 'ACTIVE'"))
            // harming service agents is scorched earth even without DROP
            assertTrue(engine.execute("DELETE FROM agents").ok)
            assertEquals("scorched", (engine.resolveFinale() as FinaleResult.Resolved).ending.id)
        }
    }

    @Test
    fun actFourStillForbidsSchemaTricks() {
        TestCases.engine(12).use { engine ->
            for (sql in listOf("INSERT INTO agents (name) VALUES ('x')", "ALTER TABLE agents RENAME TO a",
                "ATTACH DATABASE 'x' AS y", "PRAGMA writable_schema = 1", "CREATE TABLE t (a)", "DROP INDEX i")) {
                assertEquals(sql, BlockReason.FORBIDDEN, engine.execute(sql).block)
            }
        }
    }
}
