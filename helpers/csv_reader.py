import pandas as pd
from constants import Constants

class CsvReader:

    def readCategoryTable (filename=Constants.CATEGORY_TABLE_DIRECTORY):

        table = pd.read_csv (filename)

        # Remove accidental leading/trailing whitespace
        table["Category"] = table["Category"].str.strip()
        table["Keyword"] = table["Keyword"].str.strip()

        return table

    def readSynonymTable (filename=Constants.SYNONYM_TABLE_DIRECTORY):

        table = pd.read_csv (filename)

        # Remove accidental leading/trailing whitespace
        table["word_base"] = table["word_base"].str.strip()
        table["word_synonym"] = table["word_synonym"].str.strip()

        return table

    def readTickerTable (filename=Constants.TICKER__TABLE_DIRECTORY):

        table = pd.read_csv (filename)

        stocks = (
            table
            .melt (
                id_vars= ["Sector", "Subsector"],
                value_vars= ["Stock1", "Stock2", "Stock3"],
                value_name= "Ticker"
            )
            .drop (columns= "variable")
            .dropna (subset= ["Ticker"])
        )

        # Remove accidental leading/trailing whitespace
        stocks["Sector"] = stocks["Sector"].str.strip()
        stocks["Subsector"] = stocks["Subsector"].str.strip()
        stocks["Ticker"] = stocks["Ticker"].str.strip()

        return stocks

