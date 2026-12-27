package com.helios.schemazero.data

import android.content.Context
import androidx.room.Room
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object DataModule {
    @Provides
    @Singleton
    fun saveDatabase(@ApplicationContext context: Context): SaveDatabase =
        Room.databaseBuilder(context, SaveDatabase::class.java, "player_save.db").build()

    @Provides
    fun saveDao(db: SaveDatabase): SaveDao = db.dao()
}
