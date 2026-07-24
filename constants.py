class Constants:


    # API_KEY = "ZwALA2z5YgFyYPVF9YCiWHsd2tzss72GmdOQOA6NeH89Qbk2" # HIDE THIS SECRET !!!
    # API_KEY = "kGIlPusHVstp601o9NTF2AATZCiulE7kNNrsAoQRgTIwEd3e" # HIDE THIS SECRET !!!
    API_KEY = "mqipGKfCFMEjNjCrT24zQiuBEfBEAE0LWNvdHuIgZEGxpals" # HIDE THIS SECRET !!!

    DATABASE_DIRECTORY = "database/database-local.db"
    CATEGORY_TABLE_DIRECTORY = "database/category-data.csv"
    TICKER__TABLE_DIRECTORY = "database/ticker-data.csv"
    SYNONYM_TABLE_DIRECTORY = "database/synonym-data.csv"
    API_LINK = "https://api.nytimes.com/svc/archive/v1/{year}/{month}.json"
    API_SLEEP = 12
    YFINANCE_PERIOD = "60y"
    YFINANCE_INTERVAL = "1d"
    YFINANCE_TRACKER = "Low"
    TRIGGER_DEFAULT_PERCENTILE = 99.9
    NUMBER_OF_RELEVANT_EVIDENCES = 10
    NUMBER_OF_SCORED_EVIDENCES = 2

    CATEGORY_TOTAL_SCORE = 'Total Score'
    
    DEFAULT_YEAR_RANGE = [1986+i for i in range (40)]
    DEFAULT_MONTH_RANGE = [1+i for i in range (12)]