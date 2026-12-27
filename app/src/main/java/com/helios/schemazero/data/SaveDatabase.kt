package com.helios.schemazero.data

import androidx.room.ColumnInfo
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase
import androidx.room.Update
import kotlinx.coroutines.flow.Flow

/** Player save data only. Player SQL never runs here: it runs in the sandboxed incident database. */
@Entity(tableName = "mission_progress")
data class MissionProgress(
    @PrimaryKey val missionId: String,
    val status: String = STATUS_ACTIVE,
    /** Comma separated checkpoint ids. */
    val completedCheckpoints: String = "",
    val briefingSeen: Boolean = false,
    val noise: Int = 0,
    val queries: Int = 0,
    val elapsedMs: Long = 0,
    val hintsUsed: Int = 0,
    val endingId: String? = null,
    val activeTab: Int = 0,
) {
    val completed: Set<String> get() = completedCheckpoints.split(',').filter { it.isNotBlank() }.toSet()

    companion object {
        const val STATUS_ACTIVE = "ACTIVE"
        const val STATUS_SOLVED = "SOLVED"
    }
}

@Entity(tableName = "query_tabs")
data class QueryTab(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val missionId: String,
    val position: Int,
    val title: String,
    val sql: String = "",
)

@Entity(tableName = "board_cards")
data class BoardCard(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val missionId: String,
    /** BRIEF | TABLE | CHART | NOTE */
    val kind: String,
    val title: String,
    /** JSON snapshot ([EvidenceSnapshot]) for TABLE/CHART, plain text for BRIEF/NOTE. */
    val payload: String,
    val x: Float,
    val y: Float,
    @ColumnInfo(defaultValue = "YELLOW") val color: String = "YELLOW",
)

@Entity(tableName = "board_threads")
data class BoardThread(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val missionId: String,
    val fromCard: Long,
    val toCard: Long,
    val color: String = "RED",
)

@Entity(tableName = "comms_messages")
data class CommsMessage(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val missionId: String,
    val sender: String,
    val portrait: String,
    val message: String,
    val sentAt: Long,
    val read: Boolean = false,
    /** Dedupe key so a trigger fires once per mission. */
    val triggerKey: String = "",
)

@Entity(tableName = "unlocked_cutscenes")
data class UnlockedCutscene(@PrimaryKey val id: String, val unlockedAt: Long)

@Entity(tableName = "settings")
data class Settings(
    @PrimaryKey val id: Int = 0,
    val darkTheme: Boolean = false,
    val fontScale: Float = 1f,
    val sfxVolume: Float = 0.8f,
    val musicVolume: Float = 0.5f,
    val haptics: Boolean = true,
    val prologueSeen: Boolean = false,
    val dailySolvedDay: Long = -1,
)

@Dao
interface SaveDao {
    @Query("SELECT * FROM settings WHERE id = 0") fun settings(): Flow<Settings?>
    @Query("SELECT * FROM settings WHERE id = 0") suspend fun settingsNow(): Settings?
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun saveSettings(s: Settings)

    @Query("SELECT * FROM mission_progress") fun allProgress(): Flow<List<MissionProgress>>
    @Query("SELECT * FROM mission_progress WHERE missionId = :id") fun progress(id: String): Flow<MissionProgress?>
    @Query("SELECT * FROM mission_progress WHERE missionId = :id") suspend fun progressNow(id: String): MissionProgress?
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun saveProgress(p: MissionProgress)

    @Query("SELECT * FROM query_tabs WHERE missionId = :id ORDER BY position") fun tabs(id: String): Flow<List<QueryTab>>
    @Query("SELECT * FROM query_tabs WHERE missionId = :id ORDER BY position") suspend fun tabsNow(id: String): List<QueryTab>
    @Insert suspend fun addTab(t: QueryTab): Long
    @Query("UPDATE query_tabs SET sql = :sql WHERE id = :id") suspend fun setTabSql(id: Long, sql: String)
    @Query("DELETE FROM query_tabs WHERE id = :id") suspend fun deleteTab(id: Long)

    @Query("SELECT * FROM board_cards WHERE missionId = :id ORDER BY id") fun cards(id: String): Flow<List<BoardCard>>
    @Query("SELECT * FROM board_cards WHERE missionId = :id ORDER BY id") suspend fun cardsNow(id: String): List<BoardCard>
    @Insert suspend fun addCard(c: BoardCard): Long
    @Update suspend fun updateCard(c: BoardCard)
    @Query("UPDATE board_cards SET x = :x, y = :y WHERE id = :id") suspend fun moveCard(id: Long, x: Float, y: Float)
    @Query("DELETE FROM board_cards WHERE id = :id") suspend fun deleteCard(id: Long)

    @Query("SELECT * FROM board_threads WHERE missionId = :id ORDER BY id") fun threads(id: String): Flow<List<BoardThread>>
    @Query("SELECT * FROM board_threads WHERE missionId = :id ORDER BY id") suspend fun threadsNow(id: String): List<BoardThread>
    @Insert suspend fun addThread(t: BoardThread): Long
    @Query("DELETE FROM board_threads WHERE id = :id") suspend fun deleteThread(id: Long)
    @Query("DELETE FROM board_threads WHERE fromCard = :card OR toCard = :card") suspend fun deleteThreadsOf(card: Long)

    @Query("SELECT * FROM comms_messages WHERE missionId = :id ORDER BY id") fun comms(id: String): Flow<List<CommsMessage>>
    @Query("SELECT COUNT(*) FROM comms_messages WHERE missionId = :id AND triggerKey = :key") suspend fun commsFired(id: String, key: String): Int
    @Insert suspend fun addComms(m: CommsMessage): Long
    @Query("UPDATE comms_messages SET read = 1 WHERE missionId = :id") suspend fun markCommsRead(id: String)

    @Query("SELECT * FROM unlocked_cutscenes") fun cutscenes(): Flow<List<UnlockedCutscene>>
    @Insert(onConflict = OnConflictStrategy.IGNORE) suspend fun unlockCutscene(c: UnlockedCutscene)

    @Query("DELETE FROM query_tabs WHERE missionId = :id") suspend fun clearTabs(id: String)
    @Query("DELETE FROM board_cards WHERE missionId = :id") suspend fun clearCards(id: String)
    @Query("DELETE FROM board_threads WHERE missionId = :id") suspend fun clearThreads(id: String)
    @Query("DELETE FROM comms_messages WHERE missionId = :id") suspend fun clearComms(id: String)
    @Query("DELETE FROM mission_progress WHERE missionId = :id") suspend fun clearProgress(id: String)
}

@Database(
    entities = [MissionProgress::class, QueryTab::class, BoardCard::class, BoardThread::class, CommsMessage::class,
        UnlockedCutscene::class, Settings::class],
    version = 1,
    exportSchema = true,
)
abstract class SaveDatabase : RoomDatabase() {
    abstract fun dao(): SaveDao
}
