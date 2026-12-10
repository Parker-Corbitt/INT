import sqlite3
import requests
import argparse
import json

_URL = "https://americas.api.riotgames.com"

def connectDB(database : str = "int.db") -> sqlite3.Connection:
    """
    Sets up the connection to the DB, while creating the table if it doesn't exist.
    """
    
    if not database.endswith((".db", ".sqlite", ".sqlite3")):
        database = database + ".db"
    
    conn = sqlite3.connect(database)
    conn.execute("""
       CREATE TABLE IF NOT EXISTS matches (
           matchId string,
           queueId int,
           avgRank string,
           creationTime int,
           duration int,
           gameVersion string,
           patch string,
           participants string,
           outcome int,
           blueTop int,
           blueJungle int,
           blueMiddle int,
           blueBottom int,
           blueSupport int,
           redTop int,
           redJungle int,
           redMiddle int,
           redBottom int,
           redSupport int,
           PRIMARY KEY( matchID )
       )
    """)
    
    return conn

def seedPlayers() -> list[int]:
    """
    Seeds players from each rank/division.
    BFS through each match allows for more player population. 
    
    TODO, DEFINITELY NOT DONE
    
    """
    
    l_tiers = [
        "IRON", 
        "BRONZE", 
        "SILVER", 
        "GOLD", 
        "PLATINUM", 
        "EMERALD", 
        "DIAMOND"
    ]
    
    h_tiers = [
        "MASTER",
        "GRANDMASTER",
        "CHALLENGER"
    ]
    
    divisions = ["IV", "III", "II", "I"]
    
    for tier, division in l_tiers, divisions:
        response = requests.get(
            
        )
    return None

        
def testRequest(endpoint: str, parameters: dict[str, any], key: str):
    """Test is a given endpoint + params will return a valid request

    Args:
        endpoint (str): The endpoint to hit
        params (list[str]): Any values that are passed to the endpoint
    """
    response = requests.get(
        _URL + endpoint, 
        params=parameters,
        headers={"X-Riot-Token": key}
    )
    
    return response


if __name__ == "__main__":
    
    #working on database
    
    parser = argparse.ArgumentParser(description="I.N.T., The only inter predictor you'll ever need")
    parser.add_argument("-k", "--key", type=str, required=True, help="Your Riot API key. These expire every 24 hours, so make sure yours is good if your requests are failing.")
    parser.add_argument("-d", "--database", type=str, required=False, help="Override for the default database name. Use if you want to create a second database.")
    parser.add_argument("-t", "--test", type=None, required=False, help="Test a basic preformed request with the passed key, printing the result.")
    args = parser.parse_args()
    
    key = args.key
    
    if args.database:
        conn = connectDB(args.database)
    else:
        conn = connectDB()
        
    if args.test:
        parameters = {"queue" : 420, "start" : 0, "count": 100}
        response = testRequest("/lol/match/v5/matches/by-puuid/GFtzn6dX9dnYFBl2rTpZColNAubz1THE_H6taX3c2LzubQCSWp9KHWWVNGjR8PzQFtj205REQUZ5AA/ids", parameters, key)
        x = response.json()
        print(x)
        
    # Verifies the DB creation
    # cursor = conn.cursor()
    # cursor.execute("SELECT * FROM matches LIMIT 1")
    # headers = [description[0] for description in cursor.description]
    
    # print(headers)
        
    conn.close()