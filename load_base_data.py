from apis.yfinance_loader import YFinanceLoader
from helpers.csv_reader import CsvReader
from database.database_access import DatabaseAccess
from helpers.trigger_finder import TriggerFinder
from apis.evidences_api import EvidencesApi
from constants import Constants
from datetime import datetime, timedelta
from helpers.timeseries_creator import TimeseriesCreator
from helpers.event_creator import EventCreator 
from estimators.market_reaction_estimator import MarketReactionEstimator
from estimators.effect_by_category_estimator import EffectByCategoryEstimator
from helpers.vectorize import Vectorize
from helpers.scorer import Scorer
import numpy
import pandas 

class LoadBaseData:

    def loadCategoriesToDatabase (
        databaseName=Constants.DATABASE_DIRECTORY, 
        categoryDataFilename=Constants.CATEGORY_TABLE_DIRECTORY):

        categoryTable = CsvReader.readCategoryTable (categoryDataFilename)
        databaseAccess = DatabaseAccess (databaseName)
        databaseAccess.insertCategoryTableToDatabase (categoryTable)
        databaseAccess.close()

    def loadSynonymsToDatabase (
        databaseName=Constants.DATABASE_DIRECTORY, 
        synonymDataFilename=Constants.SYNONYM_TABLE_DIRECTORY):

        synonymTable =  CsvReader.readSynonymTable (synonymDataFilename)
        databaseAccess = DatabaseAccess (databaseName)
        databaseAccess.insertSynonymTableToDatabase (synonymTable)
        databaseAccess.close ()

    def loadSectorsToDatabase (
        databaseName=Constants.DATABASE_DIRECTORY, 
        tickerDataFilename=Constants.TICKER__TABLE_DIRECTORY):

        tickerTable = CsvReader.readTickerTable (tickerDataFilename)
        databaseAccess = DatabaseAccess (databaseName)
        databaseAccess.insertTickerTableToDatabase (tickerTable)
        databaseAccess.close()

    def loadTickerTimeseriesToDatabase(databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)
        tickers, tickerIds = databaseAccess.selectTickersAndTickerIdsFromDatabase ()
        # Batched. 
        batchSize = 10
        currentBatch = 0
        numberOfTickers = len (tickers)
        startIndex = 0
        while startIndex < numberOfTickers:    
            endIndex = (currentBatch + 1) * batchSize
            if endIndex > numberOfTickers:
                endIndex = numberOfTickers
            tickersSublist = tickers[startIndex:endIndex] 
            tickerIdsSublist = tickerIds[startIndex:endIndex] 
            yFinanceLoader = YFinanceLoader (tickersSublist, tickerIdsSublist)
            yFinanceLoader.importData ()
            yFinanceLoader.createTimeseries ()
            timeseriesArray = yFinanceLoader.getOutputElements ()
            databaseAccess.multiInsertTimeseriesIntoDatabase (timeseriesArray, tickerIdsSublist)
            databaseAccess.commit ()
            startIndex = endIndex
            currentBatch += 1

        databaseAccess.close ()

    def loadSectorTimeseriesToDatabase (databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)

        # Do once per sector.
        sectors, sectorIds = databaseAccess.selectAllSectorsFromDatabase (
            includeTickers=False, includeTimeseries=False)

        batchSize = 5
        numberOfSectors = len (sectors)
        currentBatch = 0
        startIndex = 0
        while startIndex < numberOfSectors:

            endIndex = (currentBatch + 1) * batchSize
            if endIndex > numberOfSectors:
                endIndex = numberOfSectors
                
            sectorsSublist = databaseAccess.multiSelectSectorFromDatabase (
                sectorIds [startIndex:endIndex], includeTickers=True, includeTimeseries=True)
            sectorIdsSublist = [sector.getId () for sector in sectorsSublist]
        
            timeseriesArray = []
            for sector in sectorsSublist:
                timeseries = TimeseriesCreator.createTimeseriesForSector (sector)
                timeseriesArray.append (timeseries)

            databaseAccess.multiInsertSectorTimeseriesIntoDatabase (
                timeseriesArray, sectorIdsSublist)
            databaseAccess.commit ()

            currentBatch += 1
            startIndex = endIndex

        databaseAccess.close ()

    def loadTriggersToDatabase (
        percentile=Constants.TRIGGER_DEFAULT_PERCENTILE,     
        databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)
        # No need for the tickers here! Only sector data used. 
        sectors, sectorIds = databaseAccess.selectAllSectorsFromDatabase (
            includeTickers=False, includeTimeseries=False)
        

        triggers = []
        maximumArraySize = 1000000

        # Similar batched approach here.
        batchSize = 5
        numberOfSectors = len (sectors)
        currentBatch = 0
        startIndex = 0
        while startIndex < numberOfSectors: 

            endIndex = (currentBatch + 1) * batchSize
            if endIndex > numberOfSectors:
                endIndex = numberOfSectors
                
            sectorsSublist = databaseAccess.multiSelectSectorFromDatabase (
                sectorIds [startIndex:endIndex], includeTickers=True, includeTimeseries=True)
            sectorIdsSublist = [sector.getId () for sector in sectorsSublist]

            # Loops over sector labels. 
            for sector in sectorsSublist:
                triggerFinder = TriggerFinder (sector, percentile)
                triggerFinder.execute ()
                triggers.extend (triggerFinder.getTriggers ())

            if len(triggers) > maximumArraySize:
                databaseAccess.multiInsertTriggerIntoDatabase (triggers)
                databaseAccess.commit ()
                triggers = []

            startIndex = endIndex
            currentBatch += 1

        if len (triggers) != 0:
            databaseAccess.multiInsertTriggerIntoDatabase (triggers)
        databaseAccess.close ()

    def loadEvidencesToDatabase (databaseName=Constants.DATABASE_DIRECTORY,
        yearRange = Constants.DEFAULT_YEAR_RANGE, 
        monthRange = Constants.DEFAULT_MONTH_RANGE):

        databaseAccess = DatabaseAccess (databaseName)
        
        evidences = []
        maximumArraySize = 1000000

        for year in yearRange:
            for month in monthRange:
                
                evidencesApi = EvidencesApi (year, month)
                evidencesApi.fetchArticles ()
                evidences.extend (evidencesApi.parseArticlesToEvidences ())

                # Notice for insert queries we just have to worry that they don't get too big...
                if len (evidences) > maximumArraySize:
                    databaseAccess.multiInsertEvidenceIntoDatabaseWithoutCategoryScores (evidences)
                    databaseAccess.commit ()
                    evidences = []

        if len(evidences) != 0:
            databaseAccess.multiInsertEvidenceIntoDatabaseWithoutCategoryScores (evidences)

        databaseAccess.close ()

    def loadEvidenceCategoryScoresToDatabase (databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)
        distinctDates = databaseAccess.selectDistinctEvidenceDatesFromDatabase ()
        categoryTable = databaseAccess.selectAllCategoriesFromDatabase ()
        batchSize = 10
        currentBatch = 0
        startIndex = 0
        numberOfDates = len (distinctDates)

        while startIndex < numberOfDates: 
            endIndex = (currentBatch + 1) * batchSize
            if endIndex > numberOfDates:
                endIndex = numberOfDates 
            # Category scores don't exist yet, so we do not need to include them of course.
            evidencesPreProcessed = databaseAccess.multiSelectEvidenceFromDatabaseByDates (
                distinctDates[startIndex:endIndex], includeCategoryScores=False, sortByScores=False)
            evidencesPostProcessed = []
            for evidence in evidencesPreProcessed:
                evidence = Scorer.scoreEvidence (evidence, categoryTable)
                evidencesPostProcessed.append (evidence)

            databaseAccess.multiInsertEvidenceCategoryScoreIntoDatabase (evidencesPostProcessed)
            databaseAccess.commit ()

            currentBatch += 1 
            startIndex = endIndex

        databaseAccess.close ()


    def loadEventsToDatabase (databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)

        # Select the categories.
        categoriesMap = databaseAccess.selectAllCategoriesFromDatabase ()
        categories = list (categoriesMap.keys ())
        # The 'Total Score' category is included separatedly, of course. 
        categories.append (Constants.CATEGORY_TOTAL_SCORE)
        
        # Selects all distinct dates. 
        distinctDates = databaseAccess.selectDistinctEvidenceDatesFromDatabase ()

        # Similar batching procedure as before for selecting the evidences from DB. 

        batchSize = 10
        currentBatch = 0
        startIndex = 0
        numberOfDates = len (distinctDates)

        while startIndex < numberOfDates: 
            endIndex = (currentBatch + 1) * batchSize
            if endIndex > numberOfDates:
                endIndex = numberOfDates 
            # This time we want the category scores too. 
            # evidencesSublist = (
            #     databaseAccess.multiSelectEvidenceFromDatabaseByDates (
            #     distinctDates[startIndex:endIndex], 
            #     includeCategoryScores=True, sortByScores=True)
            # )
            evidencesByCategorySublist, evidenceCategories = (
                databaseAccess.multiSelectEvidenceFromDatabaseOrderByCategory (
                    distinctDates[startIndex:endIndex], includeCategoryScores=True)
            )

            evidencesToDatesAndCategoriesMap = {}

            for evidence, category in zip (evidencesByCategorySublist, evidenceCategories):
                evidencesToDatesAndCategoriesMap.setdefault (
                    evidence.getDate (), {}).setdefault (category, []).append (evidence)


            # Let's update variables already...
            startIndex = endIndex 
            currentBatch += 1

            # Actual processing step. 

            # Separate evidences by dates. 
            evidencesToDatesMap = {}
            for date, evidenceCategoryMap in evidencesToDatesAndCategoriesMap.items ():
                evidencesToDatesMap [date] = evidenceCategoryMap [Constants.CATEGORY_TOTAL_SCORE]


            # Loops over distinct dates. One unique event constructed for each. 
            events = []
            for date, linkedEvidences in evidencesToDatesMap.items ():
                # The overhead in this step is inevitable I think. Notice we actually need to sort 
                # the evidences by category score each time again for each of the categories, 
                # unfortunately. On the other hand, we only need the evidences of the sake of their 
                # ids, so we do not need to load the *entire* table. Can skip the category scores.
                # THINK IF WE CAN SIMPLIFY OR POSSIBLY EVEN TOTALLY REMOVE THIS STEP SOMEHOW!!!
                topEvidenceByCategory = {}
                for category in categories:
                    # No need to re-load category scores here. 
                    topEvidenceByCategory [category] = (
                        evidencesToDatesAndCategoriesMap [date][category]
                        [:Constants.NUMBER_OF_SCORED_EVIDENCES])
                event = EventCreator.createEvent (date, linkedEvidences, topEvidenceByCategory)
                events.append (event)

            # It is an object that occupies a lot of memory. Want to insert and cleanup each time. 
            databaseAccess.multiInsertEventIntoDatabase (events)
            databaseAccess.commit ()
            events = []

        databaseAccess.close ()


    def estimateResponse (date, databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)

        # Tickers not used here.
        sectors, sectorIds = databaseAccess.selectAllSectorsFromDatabase (
            includeTickers=False, includeTimeseries=True)
        event = databaseAccess.selectEventByDate (date, includeCategoryScores=True)

        
        mre = MarketReactionEstimator (sectors, event, daysInFuture=13000)
        mre.buildTable ()
        

    def estimateEffectByCategory (
        category, maximumNumberOfEvents, databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)
        # Include category scores as we display on table. 
        events = databaseAccess.multiSelectEventsByCategorySorted (
            category, maximumNumberOfEvents, includeCategoryScores=True)
        # Again tickers not used here.
        sectors, sectorIds = databaseAccess.selectAllSectorsFromDatabase (
            includeTickers=False, includeTimeseries=False)
        
        dates = [event.getDate () for event in events]
        
        sectorAndDatePairs = []
        for sector in sectors: 
            for date in dates: 
                sectorAndDatePairs.append ((sector, date))
        timeseriesElements = databaseAccess.selectSectorTimeseriesBySectorIdAndDate (
            sectorAndDatePairs)
        timeseriesElementBySector = {}
        for timeseriesElement, pair in zip (timeseriesElements, sectorAndDatePairs):
            sector = pair [0]
            timeseriesElementBySector.setdefault (sector, []).append (timeseriesElement)

        ece = EffectByCategoryEstimator (category, events, timeseriesElementBySector)
        ece.buildTable ()


        
    def extractVectorizedScoresAsCsv (
        sectorName='Aggregate', databaseName=Constants.DATABASE_DIRECTORY):


        databaseAccess = DatabaseAccess (databaseName)
        datesAsString = databaseAccess.selectDistinctEventDatesFromDatabase ()
        dates = [datetime.fromisoformat (d) for d in datesAsString]
        
        sector = databaseAccess.selectSectorFromDatabaseByName (sectorName)
        timeseries = sector.getTimeseries ()
        timeseriesMap = {}
        for timeseriesElement in timeseries:
            timeseriesMap [timeseriesElement.getDate ()] = timeseriesElement

        categoriesMap = databaseAccess.selectAllCategoriesFromDatabase ()
        categories = list (categoriesMap.keys ())
        categories.append (Constants.CATEGORY_TOTAL_SCORE)


        numberOfDates = len (dates)
        batchSize = 10
        currentBatch = 0
        startIndex = 0
        isFirstBatch = True
        while startIndex < numberOfDates:
            endIndex = (currentBatch + 1) * batchSize
            if endIndex > numberOfDates:
                endIndex = numberOfDates
            datesSublist = dates [startIndex:endIndex] 
            events = databaseAccess.multiSelectEventsFromDatabaseByDates (
                datesSublist, includeCategoryScores=True, 
                includeEvidencesByCategory=False, includeEvidences=False)

            rows = []

            for event in events:
                date = event.getDate ()
                timeseriesElement = timeseriesMap.get (date)
                # We do NOT want to vecorize incomplete data !
                if timeseriesElement == None:
                    continue
                row = {}
                row["date"] = date
                for category in categories:
                    row[category] = event.getCategoryScores () [category]
                row["variation"] = timeseriesElement.getVariation ()
                rows.append (row)
                
            table = pandas.DataFrame (rows)
            table.to_csv ("vectorized_scores.csv", 
                mode="w" if isFirstBatch else "a",
                header=isFirstBatch,
                index=False
            )
            isFirstBatch = False
            startIndex = endIndex
            currentBatch += 1
                
    def extractVectorizedAsCsv (databaseName=Constants.DATABASE_DIRECTORY):


        sectorName = 'Aggregate'

        databaseAccess = DatabaseAccess (databaseName)
        datesAsString = databaseAccess.selectDistinctEventDatesFromDatabase ()
        dates = [datetime.fromisoformat (d) for d in datesAsString]
        
        sector = databaseAccess.selectSectorFromDatabaseByName (sectorName)
        timeseries = sector.getTimeseries ()
        timeseriesMap = {}
        for timeseriesElement in timeseries:
            timeseriesMap [timeseriesElement.getDate ()] = timeseriesElement



        batchSize = 10
        numberOfDates = len (dates)
        currentBatch = 0
        startIndex = 0
        isFirstBatch = True


        synonyms = databaseAccess.selectAllSynonymsFromDatabase ()

        wordsDictionary = {}

        for key, value in synonyms.items ():
            wordsDictionary[value] = 0.0

        
        while startIndex < numberOfDates:

            endIndex = (currentBatch + 1) * batchSize 
            if endIndex > numberOfDates:
                endIndex = numberOfDates

            datesSublist = dates[startIndex:endIndex]
            events = databaseAccess.multiSelectEventsFromDatabaseByDates (
                datesSublist, includeCategoryScores=False, includeEvidencesByCategory=False)
            rows = []
            for event in events:
                date = event.getDate ()
                timeseriesElement = timeseriesMap.get (date)
                if timeseriesElement == None:
                    continue
                row = {}
                row ["date"] = date
                vectorizedArray = Vectorize.createVectorizedArray (event, wordsDictionary, synonyms)
                for key, value in vectorizedArray.items ():
                    row[key] = value
                row["variation"] = timeseriesElement.getVariation ()
                rows.append (row)
            
            table = pandas.DataFrame (rows)
            table.to_csv (
                "vectorized_words.csv", 
                mode="w" if isFirstBatch else "a",
                header=isFirstBatch,
                index=False
            )
            startIndex = endIndex
            currentBatch += 1 
            isFirstBatch = False


LoadBaseData.loadCategoriesToDatabase ()
LoadBaseData.loadSynonymsToDatabase ()
LoadBaseData.loadSectorsToDatabase ()
LoadBaseData.loadTickerTimeseriesToDatabase ()
LoadBaseData.loadSectorTimeseriesToDatabase ()
LoadBaseData.loadTriggersToDatabase ()
LoadBaseData.loadEvidencesToDatabase ()
LoadBaseData.loadEvidenceCategoryScoresToDatabase ()
LoadBaseData.loadEventsToDatabase ()

# LoadBaseData.estimateResponse ()
# LoadBaseData.estimateEffectByCategory ()
# LoadBaseData.extractVectorizedScoresAsCsv ()
# LoadBaseData.extractVectorizedAsCsv ()