import sqlite3

connection = sqlite3.connect ("database-local.db")
cursor = connection.cursor ()
connection.execute ("PRAGMA foreign_keys = ON")

cursor.execute (
    """
    CREATE TABLE IF NOT EXISTS sectors (
        id TEXT PRIMARY KEY, 
        name TEXT NOT NULL, 
        UNIQUE (name)
    );
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS sectorTimeseries (
            id TEXT PRIMARY KEY, 
            sectorId TEXT NOT NULL, 
            date TEXT NOT NULL, 
            price REAL, 
            logPrice REAL, 
            variation REAL,
            FOREIGN KEY (sectorId) REFERENCES sectors(id),
            UNIQUE (sectorId, date)
        );
    """

)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS tickers (
            id TEXT PRIMARY KEY, 
            ticker TEXT NOT NULL, 
            sectorId TEXT NOT NULL,
            FOREIGN KEY (sectorId) REFERENCES sectors(id)
        );
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS timeseries (
            id TEXT PRIMARY KEY, 
            tickerId TEXT NOT NULL, 
            date TEXT NOT NULL, 
            price REAL, 
            logPrice REAL, 
            variation REAL,
            FOREIGN KEY (tickerId) REFERENCES tickers(id),
            UNIQUE (tickerId, date)
        );

    """
)
cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY, 
            category TEXT NOT NULL, 
            keyword TEXT NOT NULL,
            UNIQUE (category, keyword)
        );
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS synonyms (
            id INTEGER PRIMARY KEY, 
            word TEXT NOT NULL, 
            synonym TEXT NOT NULL, 
            UNIQUE (word, synonym)
        );
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS evidences (
            id TEXT PRIMARY KEY, 
            headline TEXT NOT NULL, 
            summary TEXT NOT NULL,
            date TEXT NOT NULL
        );
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS triggers (
            id TEXT PRIMARY KEY, 
            sectorTimeseriesId TEXT NOT NULL, 
            sectorId TEXT NOT NULL, 
            percentile REAL,
            date TEXT NOT NULL,
            FOREIGN KEY (sectorTimeseriesId) REFERENCES sectorTimeseries(id),
            FOREIGN KEY (sectorId) REFERENCES sectors(id),
            UNIQUE (sectorTimeseriesId, sectorId, date)
        );
    """
)


cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS evidenceCategoryScores (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL, 
            evidenceId TEXT NOT NULL,
            score REAL,
            FOREIGN KEY (evidenceId) REFERENCES evidences(id),
            UNIQUE (category, evidenceId)
        );
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY, 
            date TEXT NOT NULL,
            UNIQUE (date)
        )
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS eventCategoryScores (
            id INTEGER PRIMARY KEY, 
            category TEXT NOT NULL, 
            eventId TEXT NOT NULL, 
            score REAL, 
            FOREIGN KEY (eventId) REFERENCES events (id),
            unique (category, eventId)
        );
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS topEvidences (
            id INTEGER PRIMARY KEY, 
            evidenceId TEXT NOT NULL, 
            eventId TEXT NOT NULL, 
            score REAL,
            FOREIGN KEY (eventId) REFERENCES events (id), 
            FOREIGN KEY (evidenceId) REFERENCES evidences (id),
            unique (evidenceId, eventId)
        )
    """
)

cursor.execute (
    """
        CREATE TABLE IF NOT EXISTS eventEvidencesByCategory (
            id INTEGER PRIMARY KEY, 
            category TEXT NOT NULL, 
            eventId TEXT NOT NULL, 
            evidenceId TEXT NOT NULL, 
            score REAL, 
            FOREIGN KEY (eventId) REFERENCES events (id),
            FOREIGN KEY (evidenceId) REFERENCES evidences (id),
            UNIQUE (category, eventId, evidenceId)
        );
    """
)

cursor.execute ("CREATE INDEX IF NOT EXISTS idx_tickers_sectorId ON tickers(sectorId);")
# cursor.execute ("CREATE INDEX IF NOT EXISTS idx_timeseries_tickerId ON timeseries(tickerId);")
# cursor.execute ("CREATE INDEX IF NOT EXISTS idx_sectorTimeseries_sectorId ON sectorTimeseries(sectorId);")
cursor.execute ("CREATE INDEX IF NOT EXISTS idx_evidenceCategoryScores_evidenceId ON evidenceCategoryScores(evidenceId);")
cursor.execute ("CREATE INDEX IF NOT EXISTS idx_eventCategoryScores_eventId ON eventCategoryScores(eventId);")
cursor.execute ("CREATE INDEX IF NOT EXISTS idx_topEvidences_eventId ON topEvidences(eventId);")
# cursor.execute ("CREATE INDEX IF NOT EXISTS idx_topEvidences_evidenceId ON topEvidences(evidenceId);")
cursor.execute ("CREATE INDEX IF NOT EXISTS idx_eventEvidencesByCategory_eventId ON eventEvidencesByCategory(eventId);")
# cursor.execute ("CREATE INDEX IF NOT EXISTS idx_eventEvidencesByCategory_evidenceId ON eventEvidencesByCategory(evidenceId);")
# cursor.execute ("CREATE INDEX IF NOT EXISTS idx_triggers_sectorId ON triggers(sectorId);")
cursor.execute ("CREATE INDEX IF NOT EXISTS idx_evidences_date ON evidences(date);")
cursor.execute ("CREATE INDEX IF NOT EXISTS idx_triggers_date ON triggers(date);")

## POTENTIALLY ADD IN THE FUTURE:

# cursor.execute ("CREATE INDEX IF NOT EXISTS idx_evidenceCategoryScores_category_score ON evidenceCategoryScores(category, score DESC);")
# cursor.execute ("CREATE INDEX IF NOT EXISTS idx_eventCategoryScores_category_score ON eventCategoryScores(category, score DESC);")

connection.commit ()
connection.close ()