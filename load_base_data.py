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

        yFinanceLoader = YFinanceLoader (tickers, tickerIds)
        yFinanceLoader.importData ()
        yFinanceLoader.createTimeseries ()
        timeseriesArray = yFinanceLoader.getOutputElements ()

        databaseAccess.multiInsertTimeseriesIntoDatabase (timeseriesArray, tickerIds)
        databaseAccess.close ()

    def loadSectorTimeseriesToDatabase (databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)
        # Notice we need the tickers and timeseries, since we will use them to calculate the 
        # timeseries for the sector
        sectors, sectorIds = databaseAccess.selectAllSectorsFromDatabase (
            includeTickers=True, includeTimeseries=True)
        timeseriesArray = []
        for sector in sectors:
            timeseries = TimeseriesCreator.createTimeseriesForSector (sector)
            timeseriesArray.append (timeseries)

        databaseAccess.multiInsertSectorTimeseriesIntoDatabase (timeseriesArray, sectorIds)
        databaseAccess.close ()

    def loadTriggersToDatabase (
        percentile=Constants.TRIGGER_DEFAULT_PERCENTILE,     
        databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)
        # No need for the tickers here! Only sector data used. 
        sectors, sectorIds = databaseAccess.selectAllSectorsFromDatabase (
            includeTickers=False, includeTimeseries=True)
        triggers = []

        # Loops over sector labels. 
        for sector in sectors:
            triggerFinder = TriggerFinder (sector, percentile)
            triggerFinder.execute ()
            triggers.extend (triggerFinder.getTriggers ())

        databaseAccess.multiInsertTriggerIntoDatabase (triggers)
        databaseAccess.close ()

    def loadEvidencesToDatabase (databaseName=Constants.DATABASE_DIRECTORY,
        yearRange = Constants.DEFAULT_YEAR_RANGE, 
        monthRange = Constants.DEFAULT_MONTH_RANGE):

        databaseAccess = DatabaseAccess (databaseName)
        
        evidences = []

        for year in yearRange:
            for month in monthRange:
                
                evidencesApi = EvidencesApi (year, month)
                evidencesApi.fetchArticles ()
                evidences.extend (evidencesApi.parseArticlesToEvidences ())

        databaseAccess.multiInsertEvidenceIntoDatabaseWithoutCategoryScores (evidences)
        databaseAccess.close ()

    def loadEvidenceCategoryScoresToDatabase (databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)
        # This method is explicitly used to score the event, so we need the categoryScores. 
        evidencesPreProcessed = databaseAccess.selectAllEvidencesFromDatabase (
            includeCategoryScores=True)
        categoryTable = databaseAccess.selectAllCategoriesFromDatabase ()
        evidencesPostProcessed = []
        for evidence in evidencesPreProcessed:
            evidence = Scorer.scoreEvidence (evidence, categoryTable)
            evidencesPostProcessed.append (evidence)

        databaseAccess.multiInsertEvidenceCategoryScoreIntoDatabase (evidencesPostProcessed)
        databaseAccess.close ()


    def loadEventsToDatabase (databaseName=Constants.DATABASE_DIRECTORY):

        databaseAccess = DatabaseAccess (databaseName)
        
        # Selects (all!) evidences and separates by dates.
        evidencesToDatesMap = {}
        # For this one, neeeds to load categoryScores too, since they are used to calculate the 
        # category scores for the entire event. Note that we are sorting by scores descending, 
        # this way we guarantee that the "most important" evidences come first. 
        evidences = databaseAccess.selectAllEvidencesFromDatabaseSorted (includeCategoryScores=True)
        for evidence in evidences:
            evidencesToDatesMap.setdefault (evidence.getDate (), []).append (evidence)

        # Select the categories.
        categoriesMap = databaseAccess.selectAllCategoriesFromDatabase ()
        categories = list (categoriesMap.keys ())
        # The 'Total Score' category is included separatedly, of course. 
        categories.append (Constants.CATEGORY_TOTAL_SCORE)

        # Loops over distinct dates. One unique event constructed for each. 
        events = []
        for date, linkedEvidences in evidencesToDatesMap.items ():
            # The overhead in this step is inevitable. On the other hand, we only need the evidences
            # for the sake of their ids, so we do not need to load the *entire* table. Can skip the 
            # category scores.
            topEvidenceByCategory = {}
            for category in categories:
                # No need to re-load category scores here. 
                topEvidenceByCategory [category] = (
                    databaseAccess.multiSelectBestScoredEvidenceFromDatabaseByDateAndCategory (
                        date, category, 
                        Constants.NUMBER_OF_SCORED_EVIDENCES, includeCategoryScores=False)
                )
            event = EventCreator.createEvent (date, linkedEvidences, topEvidenceByCategory)
            events.append (event)

        databaseAccess.multiInsertEventIntoDatabase (events)
        databaseAccess.close ()
        






    def estimateResponse (databaseName=Constants.DATABASE_DIRECTORY):

        date = "1987-10-19 00:00:00" # EXAMPLE! 

        databaseAccess = DatabaseAccess (databaseName)

        # Tickers not used here.
        sectors, sectorIds = databaseAccess.selectAllSectorsFromDatabase (
            includeTickers=False, includeTimeseries=True)

        event = databaseAccess.selectEventByDate (date, includeCategoryScores=True)
        event.setDate (date)
        

        mre = MarketReactionEstimator (sectors, event, daysInFuture=13000)
        mre.buildTable ()
        

    def estimateEffectByCategory (databaseName=Constants.DATABASE_DIRECTORY):
        category = 'Financial Markets'
        maximumNumberOfEvents = 10
        databaseAccess = DatabaseAccess (databaseName)
        # Include category scores as we display on table. 
        events = databaseAccess.multiSelectEventsByCategorySorted (
            category, maximumNumberOfEvents, includeCategoryScores=True)
        # Again tickers not used here.
        sectors, sectorIds = databaseAccess.selectAllSectorsFromDatabase (
            includeTickers=False, includeTimeseries=True)
        sectorNames = [sector.getName () for sector in sectors]
        dates = [event.getDate () for event in events]
        timeseriesElementBySector = []
        for sectorId in sectorIds: 
            timeseriesElements = []
            for date in dates: 
                timeseriesElement = databaseAccess.selectSectorTimeseriesBySectorIdAndDate (
                    sectorId, date)
                timeseriesElements.append (timeseriesElement)
            timeseriesElementBySector.append (timeseriesElements)
        ece = EffectByCategoryEstimator (category, sectorNames, events, timeseriesElementBySector)
        ece.buildTable ()

    def estimateEffectByCategoryAndSector (databaseName=Constants.DATABASE_DIRECTORY):
        category = 'Pandemic'
        sectorName = 'Aggregate'
        daysInTheFuture = [10, 30, 180, 360, 720] # Days
        maximumNumberOfEvents = 10
        databaseAccess = DatabaseAccess (databaseName)
        # In this case include category scores as used to display in table. 
        events = databaseAccess.multiSelectEventsByCategorySorted (
            category, maximumNumberOfEvents, includeCategoryScores=True)
        query = """SELECT id FROM sectors WHERE name = ?"""
        resultElement = databaseAccess.executeGenericSelectQuery (query, (sectorName,))
        sectorId = resultElement[0]
        dates = [event.getDate () for event in events]
        timeseriesElementByDaysInTheFuture = []
        for dayInTheFuture in daysInTheFuture: 
            timeseriesElements = []
            for date in dates: 
                lookupDate = date + timedelta (dayInTheFuture)
                timeseriesElement = databaseAccess.selectSectorTimeseriesBySectorIdAndDate (
                    sectorId, lookupDate)
                timeseriesElements.append (timeseriesElement)
            timeseriesElementBySector.append (timeseriesElements)
        ece = EffectByCategoryEstimatorAndSector (
            category, sectorName, daysInTheFuture, events, timeseriesElementByDaysInTheFuture)
        ece.buildTable ()

        
    def extractVectorizedScoresAsCsv (databaseName=Constants.DATABASE_DIRECTORY):

        sectorName = 'Aggregate'

        databaseAccess = DatabaseAccess (databaseName)
        dates = databaseAccess.selectDatesFromEvents ()
        eventsByDate = [databaseAccess.selectEventsFromDatabase (date) for date in dates]

        sector = databaseAccess.selectSectorFromDatabase (sectorName)
        timeseries = sector.getTimeseries ()
        timeseriesMap = {}
        for timeseriesElement in timeseries:
            timeseriesMap [timeseriesElement.getDate ()] = timeseriesElement

        dates = [datetime.fromisoformat (d) for d in dates]
        timeseriesElementByDate = [timeseriesMap.get (date) for date in dates]
        variationsByDate = []
        for te in timeseriesElementByDate:
            if te == None:
                variationsByDate.append (None)
            else:
                variationsByDate.append (te.getVariation ())

        categories = list (eventsByDate [0][0].getCategoryScores ().keys ())

        rows = []
        for date, variation, events in zip (dates, variationsByDate, eventsByDate):
            event = events [0]
            row = {}
            row["date"] = date
            for category in categories:
                row[category] = event.getCategoryScores () [category]
            row["variation"] = variation
            rows.append (row)
            
        table = pandas.DataFrame (rows)
        table.to_csv ("vectorized_scores.csv", index=False)
            
    def extractVectorizedAsCsv (databaseName=Constants.DATABASE_DIRECTORY):


        sectorName = 'Aggregate'

        databaseAccess = DatabaseAccess (databaseName)
        dates = databaseAccess.selectDatesFromEvents ()
        eventsByDate = [databaseAccess.selectEventsFromDatabase (date) for date in dates]

        sector = databaseAccess.selectSectorFromDatabase (sectorName)
        timeseries = sector.getTimeseries ()
        timeseriesMap = {}
        for timeseriesElement in timeseries:
            timeseriesMap [timeseriesElement.getDate ()] = timeseriesElement

        dates = [datetime.fromisoformat (d) for d in dates]
        timeseriesElementByDate = [timeseriesMap.get (date) for date in dates]
        variationsByDate = []
        for te in timeseriesElementByDate:
            if te == None:
                variationsByDate.append (None)
            else:
                variationsByDate.append (te.getVariation ())

        categories = list (eventsByDate [0][0].getCategoryScores ().keys ())

        rows = []
        wordsDictionary = {}

        synonyms = databaseAccess.selectSynonymsFromDatabase ()

        for key, value in synonyms.items ():
            wordsDictionary[value] = 0.0

        for date, variation, events in zip (dates, variationsByDate, eventsByDate):
            event = events [0]
            row = {}
            row["date"] = date
            vectorizedArray = Vectorize.createVectorizedArray (event, wordsDictionary, synonyms)
            for key, value in vectorizedArray.items ():
                row[key] = value
            row["variation"] = variation
            rows.append (row)
            
        table = pandas.DataFrame (rows)
        table.to_csv ("vectorized_words.csv", index=False)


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