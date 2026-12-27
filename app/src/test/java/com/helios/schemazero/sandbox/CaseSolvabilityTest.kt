package com.helios.schemazero.sandbox

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CaseSolvabilityTest {

    @Test
    fun everyCheckpointIsSolvableWithProgressiveClearance() {
        for (n in 1..12) {
            val m = TestCases.manifest(n)
            assertTrue("${m.id} row budget", m.totalRows in 2000..5000)
            val done = mutableSetOf<String>()
            TestCases.engine(n).use { engine ->
                for (cp in m.checkpoints) {
                    engine.unlockedTables = m.unlockedTables(done)
                    val out = engine.execute(cp.canonicalSql)
                    assertTrue("${m.id}/${cp.id} ran: ${out.error}", out.ok)
                    val v = CheckpointValidator.validate(cp.validation, out.rows, out.totalRows)
                    assertTrue("${m.id}/${cp.id} validates: ${v.reason}", v.passed)
                    assertTrue("${m.id}/${cp.id} canonical query is quiet", out.noise.delta <= 2)
                    assertTrue("${m.id}/${cp.id} shape", cp.expectedShape.isNotEmpty())
                    done += cp.id
                }
            }
        }
    }

    @Test
    fun lazySelectStarNeverPassesACheckpoint() {
        for (n in 1..12) {
            val m = TestCases.manifest(n)
            TestCases.engine(n, allTables = true).use { engine ->
                for (t in m.tables.filter { it.rows >= 80 && it.name !in m.revokedTables }) {
                    val out = engine.execute("SELECT * FROM ${t.name}")
                    for (cp in m.checkpoints) {
                        val v = CheckpointValidator.validate(cp.validation, out.rows, out.totalRows)
                        assertFalse("${m.id}/${cp.id} must not pass with SELECT * FROM ${t.name}", v.passed)
                    }
                }
            }
        }
    }

    @Test
    fun lockedTablesNeedClearance() {
        for (n in 1..12) {
            val m = TestCases.manifest(n)
            val locked = m.tables.filter { it.unlockAfter != null }
            TestCases.engine(n).use { engine ->
                for (t in locked) {
                    val out = engine.execute("SELECT * FROM ${t.name} LIMIT 1")
                    assertEquals("${m.id} ${t.name}", BlockReason.LOCKED_TABLE, out.block)
                }
            }
        }
    }

    @Test
    fun accusationCulpritIsReachableFromCanonicalResults() {
        for (n in 1..11) {
            val m = TestCases.manifest(n)
            val acc = m.accusation!!
            TestCases.engine(n, allTables = true).use { engine ->
                val found = m.checkpoints.any { cp ->
                    engine.execute(cp.canonicalSql).rows.any { row -> row.any { CheckpointValidator.matches(it, acc.evidenceValue) } }
                }
                assertTrue("${m.id} evidence ${acc.evidenceValue} appears in a canonical result", found)
            }
        }
    }

    @Test
    fun revokedTableIsRefused() {
        TestCases.engine(9, allTables = true).use { engine ->
            assertEquals(BlockReason.REVOKED_TABLE, engine.execute("SELECT * FROM auth_logs LIMIT 5").block)
        }
    }
}
