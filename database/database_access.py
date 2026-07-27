import sqlite3
from structures import Sector, Ticker, TimeseriesElement, Evidence, Trigger, Event
from constants import Constants

class DatabaseAccess:

    def __init__ (self, databaseName=Constants.DATABASE_DIRECTORY):
        self.connection = sqlite3.connect (databaseName)
        self.cursor = self.connection.cursor ()
        self.connection.execute (("PRAGMA foreign_keys = ON"))

    def close (self):
        self.connection.commit ()
        self.connection.close ()
        
    def abort (self):
        self.connection.rollback ()
        self.connection.close ()

    def commit (self):
        self.connection.commit ()


    ###                               ###
    #  BEGIN OF (MULTI) INSERT QUERIES  #
    ###                               ###


    def multiInsertTriggerIntoDatabase (self, triggers):
        query = """
            INSERT INTO triggers (id, sectorTimeseriesId, sectorId, percentile, date) 
            VALUES (?, ?, ?, ?, ?);
        """
        queryMultiTuple = []
        for trigger in triggers:
            queryTuple = (
                trigger.getId (),
                trigger.getTimeseriesElement ().getId (),
                trigger.getSector ().getId (),
                trigger.getPercentile (),
                trigger.getDate ()
            )
            queryMultiTuple.append (queryTuple)
        self.cursor.executemany (query, queryMultiTuple)


    def multiInsertEvidenceIntoDatabaseWithoutCategoryScores (self, evidences):
        # The assignment and insertion of category scores is done in a subsequent step. This step 
        # inserts only the raw object into DB. The goal is to separate the API function from 
        # internal calculation functions. 
        insertEvidenceQuery = """ 
            INSERT INTO evidences (id, headline, summary, date) 
            VALUES (?, ?, ?, ?);
        """
        insertEvidenceQueryMultiTuple = []
        for evidence in evidences:
            insertEvidenceQueryTuple = (
                evidence.getId (),
                evidence.getHeadline (),
                evidence.getSummary (),
                evidence.getDate ()
            )
            insertEvidenceQueryMultiTuple.append (insertEvidenceQueryTuple)
        self.cursor.executemany (insertEvidenceQuery, insertEvidenceQueryMultiTuple)


    def multiInsertEvidenceCategoryScoreIntoDatabase (self, evidences):
        
        insertEvidenceCategoryScoreQuery = """
            INSERT INTO evidenceCategoryScores (category, evidenceId, score) VALUES (?, ?, ?);
        """
        insertEvidenceCategoryScoreQueryMultiTuple = []
        for evidence in evidences:
            categoryScores = evidence.getCategoryScores ()
            evidenceId = evidence.getId ()
            for key, value in categoryScores.items ():
                queryTuple = (key, evidenceId, value)
                insertEvidenceCategoryScoreQueryMultiTuple.append (queryTuple)
        self.cursor.executemany (
            insertEvidenceCategoryScoreQuery, insertEvidenceCategoryScoreQueryMultiTuple)


    def multiInsertTimeseriesIntoDatabase (self, timeseriesArray, tickerIds):
        query = """
            INSERT INTO timeseries (id, tickerId, date, price, logPrice, variation) 
            VALUES (?, ?, ?, ?, ?, ?);
        """
        queryMultiTuple = []
        for timeseries, tickerId in zip (timeseriesArray, tickerIds):
            for timeseriesElement in timeseries:
                queryTuple = (
                    timeseriesElement.getId (),
                    tickerId, 
                    timeseriesElement.getDate (),
                    timeseriesElement.getPrice (), 
                    timeseriesElement.getLogPrice (),
                    timeseriesElement.getVariation ()
                )
                queryMultiTuple.append (queryTuple)
        self.cursor.executemany (query, queryMultiTuple)


    def multiInsertSectorTimeseriesIntoDatabase (self, timeseriesArray, sectorIds):

        query = """
            INSERT INTO sectorTimeseries (id, sectorId, date, price, logPrice, variation) 
            VALUES (?, ?, ?, ?, ?, ?);
        """
        queryMultiTuple = []

        for timeseries, sectorId in zip (timeseriesArray, sectorIds):
            for timeseriesElement in timeseries:
                queryTuple = (
                    timeseriesElement.getId (),
                    sectorId, 
                    timeseriesElement.getDate (),
                    timeseriesElement.getPrice (), 
                    timeseriesElement.getLogPrice (),
                    timeseriesElement.getVariation ()
                )
                queryMultiTuple.append (queryTuple)

        self.cursor.executemany (query, queryMultiTuple)


    def multiInsertSectorIntoDatabaseWithoutTimeseriesElements (self, sectors):
        # We separate the responsibility of adding sectors and tickers from the responsibility of 
        # adding timeseriesElements thereof, due to the fact that these information are accessed
        # from different repositories. We want to separate the two accesses. 
        insertSectorQuery = """
            INSERT INTO sectors (id, name) VALUES (?, ?); 
        """
        insertTickerQuery = """
            INSERT INTO tickers (id, ticker, sectorId) VALUES (?, ?, ?);
        """
        insertSectorQueryMultiTuple = []
        insertTickerQueryMultiTuple = []
        for sector in sectors:
            insertSectorQueryTuple = (
                sector.getId (), 
                sector.getName ()
            )
            insertSectorQueryMultiTuple.append (insertSectorQueryTuple)
            for ticker in sector.getTickers ():
                insertTickerQueryTuple = (
                    ticker.getId (),
                    ticker.getName (),
                    sector.getId ()
                )
                insertTickerQueryMultiTuple.append (insertTickerQueryTuple)
        self.cursor.executemany (insertSectorQuery, insertSectorQueryMultiTuple)
        self.cursor.executemany (insertTickerQuery, insertTickerQueryMultiTuple)


    def multiInsertEventIntoDatabase (self, events):
        
        # OK. So to create events, we take the evidences from DB, calculate some things, and insert
        # the object back to DB. This means we can do all insertions at once. The object never 
        # comes incomplete. 

        # Query to insert raw element
        insertEventQuery = """INSERT INTO events (id, date) VALUES (?, ?);"""

        # Query to insert the event evidences by category 
        insertEventEvidencesByCategoryQuery = """
            INSERT INTO eventEvidencesByCategory (category, eventId, evidenceId, score) 
            VALUES (?, ?, ?, ?);"""

        # Query to insert the category scores
        insertCategoryScoresQuery = """
            INSERT INTO eventCategoryScores (category, eventId, score) 
            VALUES (?, ?, ?);"""

        # Query to insert the "top" evidences (current implementation - ALL evidences).
        insertEventEvidencesQuery = """
            INSERT INTO topEvidences (eventId, evidenceId, score) VALUES (?, ?, ?);"""

        # Multi tuples
        insertElementQueryMultiTuple = []
        insertEventEvidencesByCategoryQueryMultiTuple = []
        insertCategoryScoresQueryMultiTuple = []
        insertEventEvidencesQueryMultiTuple = []

        # Loop over all events provided, filling the multiTuples up. 
        for event in events: 

            # Appends tuple for inserting a raw element.
            insertEventQueryTuple = (event.getId (), event.getDate ())
            insertElementQueryMultiTuple.append (insertEventQueryTuple)

            # Appends tuple for inserting an event evidences by category element.
            topEvidencesByCategory = event.getTopEvidenceByCategory ()
            for category, evidences in topEvidencesByCategory.items ():
                for evidence in evidences:
                    insertEventEvidencesByCategoryQueryTuple = (
                        category, 
                        event.getId (), 
                        evidence.getId (), 
                        evidence.getCategoryScores () [category])
                    insertEventEvidencesByCategoryQueryMultiTuple.append (
                        insertEventEvidencesByCategoryQueryTuple)

            # Appends tuple for inserting a category scores' element.
            eventCategoryScores = event.getCategoryScores ()
            for category, score, in eventCategoryScores.items ():
                insertCategoryScoresQueryTuple = (category, event.getId (), score)
                insertCategoryScoresQueryMultiTuple.append (insertCategoryScoresQueryTuple)

            # Appends supple for inserting an event evidences' element.
            topEvidences = event.getEvidences ()
            for evidence in topEvidences:
                insertEventEvidencesQueryTuple = (
                    event.getId (), 
                    evidence.getId (), 
                    evidence.getCategoryScores () ["Total Score"])
                insertEventEvidencesQueryMultiTuple.append (insertEventEvidencesQueryTuple)

        # Actually executes the multi-insertions. 
        self.cursor.executemany (insertEventQuery, insertElementQueryMultiTuple)
        self.cursor.executemany (
            insertEventEvidencesByCategoryQuery, insertEventEvidencesByCategoryQueryMultiTuple)
        self.cursor.executemany (insertCategoryScoresQuery, insertCategoryScoresQueryMultiTuple)
        self.cursor.executemany (insertEventEvidencesQuery, insertEventEvidencesQueryMultiTuple)


    ###                             ###
    #  END OF (MULTI) INSERT QUERIES  #
    ###                             ###


    ###                             ###
    #  BEGIN OF TABLE INSERT QUERIES  #
    ###                             ###


    def insertCategoryTableToDatabase (self, table):
        query = """INSERT OR IGNORE INTO categories (category, keyword) VALUES (?, ?)"""
        queryMultiTuple = []
        for category, keyword in zip (table ["Category"], table ["Keyword"]):
            queryTuple = (category, keyword)
            queryMultiTuple.append (queryTuple)
        self.cursor.executemany (query, queryMultiTuple)


    def insertSynonymTableToDatabase (self, table):
        query = """INSERT OR IGNORE INTO synonyms (word, synonym) VALUES (?, ?)"""
        queryMultiTuple  = []
        for word, synonym in zip (table ["word_base"], table ["word_synonym"]):
            queryTuple = (word, synonym)
            queryMultiTuple.append (queryTuple)
        self.cursor.executemany (query, queryMultiTuple)


    def insertTickerTableToDatabase (self, table):

        # Creates dictionary with all sector names.
        sectorNameToTickersMap = {}
        for sectorName in table ["Sector"]:
            sectorNameToTickersMap [sectorName] = []
        
        # Loops over rows. Allocates tickers to respective sectors. 
        for sectorName, tickerName in zip (table ["Sector"], table ["Ticker"]):
            ticker = Ticker ()
            ticker.setName (tickerName)
            sectorNameToTickersMap [sectorName].append (ticker)

        sectors = []
        # Actually create sector objects and insert to db. 
        for sectorName, tickers in sectorNameToTickersMap.items ():
            sector = Sector ()
            sector.setName (sectorName)
            sector.setTickers (tickers)
            sectors.append (sector)
        
        # Inserts without timeseries elements. 
        self.multiInsertSectorIntoDatabaseWithoutTimeseriesElements (sectors)


    ###                             ###
    #  END OF TABLE INSERT QUERIES    #
    ###                             ###


    ###                               ###
    #  BEGIN OF (MULTI) SELECT QUERIES  #
    ###                               ###


    def multiSelectEventsFromDatabase (self, eventIds, 
        includeCategoryScores=False, includeEvidencesByCategory=False, includeEvidences=True):
        placeholder = ",".join ("?" for _ in eventIds)
        eventsByEventId = {}
        eventCategoryScoresById = {}
        eventEvidencesByCategoryById = {}
        evidencesById = {}
        query = """SELECT id, date FROM events 
            WHERE id IN ({placeholder})""".format(placeholder=placeholder)
        result = self.cursor.execute (query, eventIds).fetchall ()
        for resultElement in result:
            event = Event ()
            event.setId (resultElement [0])
            event.setDate (resultElement [1])
            eventsByEventId [resultElement [0]] = event

        querySelectEventCategoryScores = """
            SELECT eventId, category, score FROM eventCategoryScores 
            WHERE eventId IN ({placeholder});""".format (placeholder=placeholder)
        result = self.cursor.execute (querySelectEventCategoryScores, eventIds).fetchall ()
        for resultElement in result:
            eventCategoryScoresById.setdefault (
                resultElement [0], {}) [resultElement [1]] = resultElement [2]
        
        if includeEvidencesByCategory:
            querySelectEvidenceIdsByCategory = """
                SELECT eventId, evidenceId, category FROM eventEvidencesByCategory 
                WHERE eventId IN ({placeholder});""".format (placeholder=placeholder)
            result = self.cursor.execute (querySelectEvidenceIdsByCategory, eventIds).fetchall ()
            categoryTableEventIds = [resultElement [0] for resultElement in result]
            evidenceIds = [resultElement [1] for resultElement in result]
            categories = [resultElement [2] for resultElement in result]
            evidences = self.multiSelectEvidenceFromDatabase (evidenceIds, includeCategoryScores)
            for eventId, evidence, category in zip (categoryTableEventIds, evidences, categories):
                eventEvidencesByCategoryById.setdefault (
                    eventId, {}).setdefault (category, []).append (evidence)

        if includeEvidences:
            querySelectTopEvidenceIds = """SELECT eventId, evidenceId FROM topEvidences 
                WHERE eventId IN ({placeholder});""".format (placeholder=placeholder)
            result = self.cursor.execute (querySelectTopEvidenceIds, eventIds).fetchall ()
            topEvidenceTableEventIds = [resultElement [0] for resultElement in result]
            evidenceIds = [resultElement [1] for resultElement in result]
            topEvidences = self.multiSelectEvidenceFromDatabase (evidenceIds, includeCategoryScores)
            for eventId, evidence in zip (topEvidenceTableEventIds, topEvidences):
                evidencesById.setdefault (eventId, []).append (evidence)

        for eventId, event in eventsByEventId.items ():
            categoryScores = eventCategoryScoresById [eventId]
            relevantEvidences = evidencesById.get (eventId, [])
            evidencesByCategory = eventEvidencesByCategoryById.get (eventId, {})
            event.setCategoryScores (categoryScores)
            event.setEvidences (relevantEvidences)
            event.setTopEvidenceByCategory (evidencesByCategory)

        outputEvents = [eventsByEventId [eventIdValue] for eventIdValue in eventIds]
        return outputEvents


    def selectEventByDate (self, date, includeCategoryScores=True, includeEvidencesByCategory=True):
        query = """SELECT id FROM events WHERE date = ?;""" 
        resultElement = self.cursor.execute (query, (date,)).fetchone ()
        eventIds = [resultElement [0]]
        events = self.multiSelectEventsFromDatabase (
            eventIds, includeCategoryScores, includeEvidencesByCategory)
        return events [0]
        
    def selectAllSectorsFromDatabase (self, includeTimeseries=True, includeTickers=True):
        query = """SELECT id FROM sectors;"""
        result = self.cursor.execute (query).fetchall ()
        sectorIds = [resultElement [0] for resultElement in result]
        sectors = self.multiSelectSectorFromDatabase (sectorIds, includeTimeseries, includeTickers)
        return sectors, sectorIds
        
    def selectSectorFromDatabaseByName (self, sectorName):
        query = """SELECT id FROM sectors WHERE name = ?;"""
        resultElement = self.cursor.execute (query, (sectorName,)).fetchone ()
        sector = self.multiSelectSectorFromDatabase ([resultElement [0]]) [0]
        return sector

    def selectDistinctEventDatesFromDatabase (self):
        query = """SELECT DISTINCT date FROM events;"""
        result = self.cursor.execute (query).fetchall ()
        dates = [resultElement [0] for resultElement in result]
        return dates

    def multiSelectSectorFromDatabase (
        self, sectorIds, includeTimeseries=True, includeTickers=True):

        # Some mappings.
        sectorBySectorId = {}
        tickersBySectorId = {}
        sectorTimeseriesBySectorId = {}
        tickerTimeseriesByTickerId = {}

        # Sectors and sectorIds.
        sectorIdsPlaceholder = ",".join ("?" for _ in sectorIds)
        selectSectorsQuery = """
            SELECT id, name FROM sectors WHERE id IN ({placeholder})
        """.format (placeholder=sectorIdsPlaceholder)
        result = self.cursor.execute (selectSectorsQuery, sectorIds).fetchall ()
        for resultElement in result:
            sector = Sector ()
            sectorId = resultElement [0]
            sector.setId (sectorId)
            sector.setName (resultElement [1])
            sectorBySectorId [sectorId] = sector

        # Obtain sector timeseries if required. 
        if includeTimeseries:
            selectSectorTimeseriesQuery = """
                SELECT id, sectorId, date, price, logPrice, variation FROM sectorTimeseries 
                WHERE sectorId IN ({placeholder}) ORDER BY sectorId, date DESC;
            """.format (placeholder=sectorIdsPlaceholder)
            result = self.cursor.execute (selectSectorTimeseriesQuery, sectorIds).fetchall ()
            for resultElement in result:
                timeseriesElement = TimeseriesElement ()
                timeseriesElement.setId (resultElement[0])
                timeseriesElement.setDate (resultElement[2])
                timeseriesElement.setPrice (resultElement[3])
                timeseriesElement.setLogPrice (resultElement[4])
                timeseriesElement.setVariation (resultElement[5])
                sectorTimeseriesBySectorId.setdefault (
                    resultElement[1], []).append (timeseriesElement)
            # Set sector timeseries to sector. 
            for sectorId, timeseries in sectorTimeseriesBySectorId.items ():
                sectorBySectorId [sectorId].setTimeseries (timeseries)
            
        # Obtain the ticker information if required. 
        if includeTickers:
            sectorIdsPlaceholder = ",".join ("?" for _ in sectorIds)
            selectTickersQuery = """
                SELECT id, sectorId, ticker FROM tickers 
                WHERE sectorId IN ({placeholder}) 
                ORDER BY sectorId;""".format (placeholder=sectorIdsPlaceholder)
            result = self.cursor.execute (selectTickersQuery, sectorIds).fetchall ()
            for resultElement in result:
                ticker = Ticker()
                ticker.setId (resultElement [0])
                ticker.setName (resultElement [2])
                tickersBySectorId.setdefault (resultElement [1], []).append (ticker)
            # If timeseries elements also required to tickers, include them too. 
            if includeTimeseries:
                tickerIds = [resultElement [0] for resultElement in result]
                tickerIdsPlaceholder = ",".join ("?" for _ in tickerIds)
                selectTimeseriesQuery = """
                    SELECT id, tickerId, date, price, logPrice, variation FROM timeseries 
                    WHERE tickerId IN ({placeholder}) ORDER BY tickerId, date DESC;
                """.format (placeholder=tickerIdsPlaceholder)
                result = self.cursor.execute (selectTimeseriesQuery, tickerIds).fetchall ()
                for resultElement in result:
                    timeseriesElement = TimeseriesElement ()
                    timeseriesElement.setId (resultElement [0])
                    timeseriesElement.setDate (resultElement [2])
                    timeseriesElement.setPrice (resultElement [3])
                    timeseriesElement.setLogPrice (resultElement [4])
                    timeseriesElement.setVariation (resultElement [5])
                    tickerTimeseriesByTickerId.setdefault (
                        resultElement [1], []).append (timeseriesElement)
                # Insert timeseries element to ticker.
                for sectorId, tickers in tickersBySectorId.items ():
                    for ticker in tickers:
                        tickerId = ticker.getId ()
                        tickerTimeseries = tickerTimeseriesByTickerId [tickerId]
                        ticker.setTimeseries (tickerTimeseries)
            # Set tickers to sector if required.
            for sectorId, tickers in tickersBySectorId.items ():
                sectorBySectorId [sectorId].setTickers (tickers)
        # Extract sectors. 
        sectors = [sectorBySectorId [sectorIdValue] for sectorIdValue in sectorIds]
        return sectors

    def selectDistinctEvidenceDatesFromDatabase (self):
        query = """SELECT DISTINCT date FROM evidences;"""
        result = self.cursor.execute (query).fetchall ()
        dates = [resultElement [0] for resultElement in result]
        return dates

    def multiSelectEventsFromDatabaseByDates (self, dates, 
        includeCategoryScores, includeEvidencesByCategory=False, includeEvidences=True):
        placeholder = ",".join ("?" for _ in dates)
        query = """SELECT id FROM events WHERE date IN ({placeholder});
            """.format (placeholder=placeholder)
        result = self.cursor.execute (query, dates).fetchall ()
        eventIds = [resultElement [0] for resultElement in result]
        events = self.multiSelectEventsFromDatabase (
            eventIds, includeCategoryScores, includeEvidencesByCategory,includeEvidences)
        return events

    def multiSelectEvidenceFromDatabaseOrderByCategory (self, dates, includeCategoryScores=False):
        placeholder = ",".join ("?" for _ in dates)
        query = """
            SELECT evidences.id, evidenceCategoryScores.category FROM evidences
            JOIN evidenceCategoryScores ON evidences.id = evidenceCategoryScores.evidenceId
            WHERE evidences.date IN ({placeholder})
            ORDER BY evidenceCategoryScores.score DESC;
        """
        result = self.cursor.execute (query, dates).fetchall ()
        # We WILL have duplicate evidence Ids, because single evidence will fall under multiple 
        # categories, of course. 
        evidenceIds = [resultElement [0] for resultElement in result]
        categories = [resultElement [1] for resultElement in result]
        evidences = self.multiSelectEvidenceFromDatabase (evidenceIds, includeCategoryScores)
        return evidences, categories
        


    def multiSelectEvidenceFromDatabaseByDates (
        self, dates, includeCategoryScores=True, sortByScores=True):
        placeholder = ",".join ("?" for _ in dates)
        query = """
            SELECT id FROM evidences 
            WHERE date IN ({placeholder})""".format (placeholder=placeholder)
        # If selecting by category scores, want to do a join. 
        if includeCategoryScores and sortByScores:
            query = """
                SELECT evidences.id FROM evidences 
                JOIN evidenceCategoryScores ON evidences.id = evidenceCategoryScores.evidenceId
                WHERE evidences.date IN ({placeholder}) 
                AND evidenceCategoryScores.category = 'Total Score'
                ORDER BY evidenceCategoryScores.score DESC; 
            """.format (placeholder=placeholder)

        result = self.cursor.execute (query, dates).fetchall ()
        evidenceIds = [resultElement [0] for resultElement in result]
        evidences = self.multiSelectEvidenceFromDatabase (evidenceIds, includeCategoryScores)
        return evidences 

    def selectAllCategoriesFromDatabase (self):
        query = """ SELECT category, keyword FROM categories ORDER BY category;"""
        result = self.cursor.execute (query).fetchall ()
        categories = {}
        for category, keyword in result:
            categories.setdefault (category, []).append (keyword)
        return categories


    def selectAllSynonymsFromDatabase (self):
        query = """
            SELECT word, synonym FROM synonyms;
        """
        result = self.cursor.execute (query).fetchall ()
        synonyms = {}
        for resultElement in result:
            synonyms [resultElement[0]] = resultElement[1]
        return synonyms
    

    def multiSelectEvidenceFromDatabase (self, evidenceIds, includeCategoryScores=True):

        evidenceIdsPlaceholder = ",".join ("?" for _ in evidenceIds)
        selectEvidenceQuery = """SELECT id, date, headline, summary FROM evidences 
            WHERE id IN ({placeholder});""".format (placeholder=evidenceIdsPlaceholder)
        result = self.cursor.execute (selectEvidenceQuery, evidenceIds).fetchall ()
        evidences = []
        for resultElement in result:
            evidence = Evidence ()
            evidence.setId (resultElement [0])
            evidence.setDate (resultElement [1])
            evidence.setHeadline (resultElement [2])
            evidence.setSummary (resultElement [3])
            evidences.append (evidence)

        if includeCategoryScores:

            categoryScoresToEvidenceIdMap = {}

            selectEvidenceCategoryScoreQuery = """
                SELECT category, evidenceId, score FROM evidenceCategoryScores 
                WHERE evidenceId IN ({placeholder}) ORDER BY evidenceId;
                """.format (placeholder=evidenceIdsPlaceholder)
            result = self.cursor.execute (
                selectEvidenceCategoryScoreQuery, evidenceIds).fetchall ()

            for resultElement in result:
                categoryScoresToEvidenceIdMap.setdefault (
                    resultElement [1], {}) [resultElement[0]] = resultElement [2]

            # insert map to evidences.
            for evidence in evidences:
                evidenceId = evidence.getId ()
                categoryScores = categoryScoresToEvidenceIdMap [evidenceId]
                evidence.setCategoryScores (categoryScores)

        evidenceIdMap = {}
        for evidence in evidences:
            evidenceIdMap [evidence.getId ()] = evidence

        outputEvidences = [evidenceIdMap [evidenceIdValue] for evidenceIdValue in evidenceIds]

        return outputEvidences




    def multiSelectBestScoredEvidenceFromDatabaseByDateAndCategory (
        self, date, category, topX, includeCategoryScores=True):
        query = """
            SELECT evidences.id FROM evidences 
            JOIN evidenceCategoryScores ON evidences.id = evidenceCategoryScores.evidenceId
            WHERE evidences.date = ? AND evidenceCategoryScores.category = ? 
            ORDER BY evidenceCategoryScores.score DESC LIMIT ?;
        """
        queryTuple = (date, category, topX,)
        result = self.cursor.execute (query, queryTuple).fetchall ()
        evidenceIds = [resultElement [0] for resultElement in result]
        evidences = self.multiSelectEvidenceFromDatabase (evidenceIds, includeCategoryScores)
        return evidences


    def multiSelectSectorTimeseriesElementFromDatabase (self, elementIds):

        placeholder = ",".join ("?" for _ in elementIds)
        selectTimeseriesElementQuery = """
            SELECT id, date, price, logPrice, variation 
            FROM sectorTimeseries WHERE id IN ({placeholder})
        """.format (placeholder=placeholder)
        result = self.cursor.execute (selectTimeseriesElementQuery, elementIds).fetchall ()
        timeseriesElements = []
        for resultElement in result:
            timeseriesElement = TimeseriesElement ()
            timeseriesElement.setId (resultElement [0])
            timeseriesElement.setDate (resultElement [1])
            timeseriesElement.setPrice (resultElement [2])
            timeseriesElement.setLogPrice (resultElement [3])
            timeseriesElement.setVariation (resultElement [4])
            timeseriesElements.append (timeseriesElement)
        timeseriesElementIdMap = {}
        for timeseriesElement in timeseriesElements:
            timeseriesElementIdMap [timeseriesElement.getId ()] = timeseriesElement
        timeseriesElements = [
            timeseriesElementIdMap [timeseriesElementIdValue] 
            for timeseriesElementIdValue in elementIds]
        return timeseriesElements


    def multiSelectTriggerFromDatabase (self, triggerIds):
        placeholder = ",".join ("?" for _ in triggerIds)
        query = """
            SELECT id, sectorTimeseriesId, sectorId, percentile, date FROM triggers 
            WHERE id IN ({placeholder});""".format (placeholder=placeholder)
        result = self.cursor.execute (query, triggerIds).fetchall ()
        timeseriesElementIds = [resultElement[1] for resultElement in result]
        sectorIds = [resultElement[2] for resultElement in result]
        sectors = self.multiSelectSectorFromDatabase (
            sectorIds, includeTickers=True, includeTimeseries=True)
        timeseriesElements = self.multiSelectSectorTimeseriesElementFromDatabase (
            timeseriesElementIds)
        triggers = []
        for resultElement, sector, timeseriesElement in zip (result, sectors, timeseriesElements):
            trigger = Trigger ()
            trigger.setId (resultElement [0])
            trigger.setPercentile (resultElement [3])
            trigger.setDate (resultElement [4])
            trigger.setTimeseriesElement (timeseriesElement)
            trigger.setSector (sector)
            triggers.append (trigger)
        triggerIdMap = {}
        for trigger in triggers:
            triggerIdMap [trigger.getId ()] = trigger
        triggers = [triggerIdMap [triggerIdValue] for triggerIdValue in triggerIds]
        return triggers


    def multiSelectTriggerFromDatabaseByDate (self, date):

        query = """
            SELECT id FROM triggers WHERE date = ?;
        """
        result = self.cursor.execute (query, (date,)).fetchall ()
        triggerIds = [resultElement [0] for resultElement in result]
        triggers = self.multiSelectTriggerFromDatabase (triggerIds)
        return triggers


    def executeGenericSelectQuery (self, query, queryTuple):
        return self.cursor.execute (query, queryTuple).fetchall ()


    def selectTickersAndTickerIdsFromDatabase (self):

        query = """SELECT id, ticker FROM tickers;"""
        result = self.cursor.execute (query).fetchall ()

        tickerIds = []
        tickers = []
        for resultElement in result:
            tickerIds.append (resultElement [0])
            tickers.append (resultElement [1].replace (" ", "").replace ("$", ""))

        return tickers, tickerIds


    def multiSelectEventsByCategorySorted (self, category, maximumNumberOfEvents, 
        includeCategoryScores=True, includeEvidencesByCategory=True):
        
        # Notice that in this case the scores come sorted by the category in question. This way we 
        # can pick the most important event for a particular category. 
        query = """
            SELECT events.id from events join eventCategoryScores 
            ON events.id = eventCategoryScores.eventId 
            WHERE eventCategoryScores.category = ? 
            ORDER BY eventCategoryScores.score DESC LIMIT (?);
        """
        queryTuple = (category, maximumNumberOfEvents)
        result = self.cursor.execute (query, queryTuple).fetchall ()
        eventIds = [resultElement [0] for resultElement in result]
        events = self.multiSelectEventsFromDatabase (
            eventIds, includeCategoryScores, includeEvidencesByCategory)
        return events

    def selectSectorTimeseriesBySectorIdAndDate (self, sectorAndDatePairs): 
        placeholder = ",".join ("(?,?)" for _ in sectorAndDatePairs)
        sectorIdAndDatePairs = [
            (pairValue[0].getId (), pairValue[1]) for pairValue in sectorAndDatePairs
        ]
        flatParams =  []
        for sector, date, in sectorAndDatePairs:
            flatParams.append (sector.getId ())
            flatParams.append (date)
        query = """
            SELECT id, sectorId, date, price, logPrice, variation FROM sectorTimeseries 
            WHERE (sectorId, date) IN (VALUES ({placeholder}));
        """.format (placeholder=placeholder)
        result = self.cursor.execute (query, flatParams).fetchall ()
        timeseriesElementsByPair = {}
        for resultElement in result:
            timeseriesElement = TimeseriesElement ()
            timeseriesElement.setId (resultElement [0])
            timeseriesElement.setDate (resultElement [2])
            timeseriesElement.setPrice (resultElement [3])
            timeseriesElement.setLogPrice (resultElement [4])
            timeseriesElement.setVariation (resultElement [5])
            timeseriesElementsByPair [(resultElement[1], resultElement[2])] = timeseriesElement
        return [timeseriesElementsByPair [pairValue] for pairValue in sectorIdAndDatePairs]


    ###                       ###
    #  END OF SELECT QUERIES    #
    ###                       ###