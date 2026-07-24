import matplotlib.pyplot 
import openpyxl
from openpyxl.drawing.image import Image

class EffectByCategoryEstimator:

    def __init__ (self, category, sectorNames, events, timeseriesElementBySector):
        self.category = category
        self.sectorNames = sectorNames
        self.events = events
        self.timeseriesElementBySector = timeseriesElementBySector
    

    def buildTable (self):

        xAxis = [i+1 for i, e in enumerate (self.events)]
        topHeadlines = [event.getEvidences ()[0].getHeadline () for event in self.events]
        totalScores = [event.getCategoryScores ()['Total Score'] for event in self.events]
        xtickLabels = ["E{i}".format(i=i) for i, e in enumerate (self.events)]
        fig, ax = matplotlib.pyplot.subplots ()
        for sectorName, timeseries in zip (self.sectorNames, self.timeseriesElementBySector):
            variations = [timeseriesElement.getVariation () for timeseriesElement in timeseries]
            ax.plot (xAxis, variations, ".", label=sectorName)
        ax.grid ()
        ax.set_xticks(xAxis)
        ax.set_xticklabels(xtickLabels)
    
        ax.set_xticklabels (xtickLabels)
        ax.legend ()

        plotFile = "plot.png"
        fig.savefig (plotFile, dpi=150, bbox_inches="tight")
        matplotlib.pyplot.close ()
        
        workbook = openpyxl.Workbook ()
        ws = workbook.active
        ws.cell(row=1, column=1).value = "Market Performance Report"

        ws.cell (row=3, column=1).value = "Top Event Headlines"
        ws.cell (row=4, column=1).value = "Event Label"
        ws.cell (row=4, column=2).value = "Event Label"
        ws.cell (row=4, column=3).value = "Top Headline"
        currentRow = 4
        for xTickLabel, totalScore, topHeadline in zip (xtickLabels, totalScores, topHeadlines):
            currentRow += 1
            ws.cell (row=currentRow, column=1).value = xTickLabel
            ws.cell (row=currentRow, column=2).value = totalScore
            ws.cell (row=currentRow, column=3).value = topHeadline

        


        
        reactionsPlot = Image (plotFile)

        ws.add_image (reactionsPlot, anchor="K5")

        workbook.save ("Testfile.xlsx")
             