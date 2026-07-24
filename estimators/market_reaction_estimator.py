from structures import Sector, Event, TimeseriesElement
from datetime import datetime, timedelta
import matplotlib.pyplot
import openpyxl
from openpyxl.drawing.image import Image
import numpy 
from constants import Constants

class MarketReactionEstimator:


    def __init__ (self, sectors, event, daysInFuture):
        self.sectors : list[Sector] = sectors
        self.event : Event = event
        self.daysInFuture : int = daysInFuture


    def buildTable (self):

        evidencesByCategory = self.event.getTopEvidenceByCategory ()
        categoryScores = self.event.getCategoryScores ()
        topEvidences = self.event.getEvidences ()
        sectorNames, datestampsArray, results = self.estimateMarketReaction ()

        workbook = openpyxl.Workbook ()
        ws = workbook.active
        ws.cell(row=1, column=1).value = "Market Performance Report"
        ws.cell(row=3, column=1).value = "Event Summary"
        
        ws.cell(row=5, column=1).value = "Top Headlines"
        ws.cell(row=6, column=1).value = "Relevance Score"
        ws.cell(row=6, column=2).value = "Headline"
        currentRow = 6
        for evidence in topEvidences [0 : Constants.NUMBER_OF_RELEVANT_EVIDENCES]:
            currentRow += 1
            headline = evidence.getHeadline ()
            score = evidence.getCategoryScores () ["Total Score"]
            ws.cell (row=currentRow, column=1).value = score
            ws.cell (row=currentRow, column=2).value = headline

        currentRow+= 2
        ws.cell(row=currentRow, column=1).value = "Top Headlines By Category"
        currentRow+= 1
        ws.cell(row=currentRow, column=1).value = "Category"
        ws.cell(row=currentRow, column=2).value = "Score"
        ws.cell(row=currentRow, column=3).value = "Headline"
        for category, evidences in evidencesByCategory.items ():
            for evidence in evidences:
                currentRow += 1
                headline = evidence.getHeadline ()
                score = evidence.getCategoryScores () [category]
                ws.cell (row=currentRow, column=1).value = category
                ws.cell (row=currentRow, column=2).value = score
                ws.cell (row=currentRow, column=3).value = headline
        currentRow += 2
        ws.cell (row=currentRow, column=1).value = "Total Scores By Category"
        for category, score in categoryScores.items ():
            currentRow += 1
            ws.cell (row=currentRow, column=1).value = category
            ws.cell (row=currentRow, column=2).value = score

        fig, ax = matplotlib.pyplot.subplots ()
        ax.set_title ("Performance By Sector After Event")
        for sectorName, result, datestamps in zip (sectorNames, results, datestampsArray):
            ax.plot (datestamps, result, label=sectorName)
        ax.grid ()
        ax.set_xlabel ("Datestamps")
        ax.set_ylabel ("Index Performance")
        ax.legend ()
        plotFile = "plot.png"
        fig.savefig (plotFile, dpi=150, bbox_inches="tight")
        matplotlib.pyplot.close ()
        
        reactionsPlot = Image (plotFile)

        ws.add_image (reactionsPlot, anchor="K5")

        workbook.save ("Testfile.xlsx")

        



        




    def estimateMarketReaction (self):

        sectorNames = []
        results = []
        datestampsArray = []

        for sector in self.sectors:
            sectorName = sector.getName ()
            datestamps, result = self.estimateMarketReactionForSingleSector (sector)
            datestampsArray.append (datestamps)
            sectorNames.append (sectorName)
            results.append (result)
        
        return sectorNames, datestampsArray, results


    def estimateMarketReactionForSingleSector (self, sector):

        ## Needs to reverse due to sorting convention...
        timeseries = sector.getTimeseries () [::-1]
        
        startDate = self.event.getDate ()
        endDate = startDate + timedelta (self.daysInFuture)

        # timeseries already comes sorted in ascending order or dates. 
        # Choose indicies where we start and end our count.  
        startIndex = 0
        endIndex = 0
        for i, timeseriesElement in enumerate (timeseries):
            if timeseriesElement.getDate () == startDate:
                startIndex = i
            if timeseriesElement.getDate () == endDate:
                endIndex = i

        logReturns = [
            e.getVariation()
            for e in timeseries[startIndex:endIndex+1]
        ]

        cumulativeLogReturns = numpy.cumsum(logReturns)
        accumulatedVariation = numpy.exp(cumulativeLogReturns)

        datestamps = [
            timeseriesElement.getDate () for timeseriesElement in timeseries[startIndex:endIndex+1]]

        return datestamps, accumulatedVariation