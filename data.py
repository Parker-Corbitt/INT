import sqlite3
import requests
import argparse
import json
import time

_URL = "https://americas.api.riotgames.com"
_PLATFORM_URL = "https://na1.api.riotgames.com"

_ranks = ["iron", "bronze", "silver", "gold", "platinum", "emerald", "diamond", "master", "grandmaster", "challenger"]
_tier = ["IV", "III", "II", "I"]

_apex_endpoints = {
    "master": "/lol/league/v4/masterleagues/by-queue/{queue}",
    "grandmaster": "/lol/league/v4/grandmasterleagues/by-queue/{queue}",
    "challenger": "/lol/league/v4/challengerleagues/by-queue/{queue}",
}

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

def seedPlayers(key: str) -> list[list[str]]:
    """
    hits the League-V4 endpoint in order to grab puuids from each rank.
    The indices of the list map to rank/division, with the value at each being the
    encrypted puuid. We're only taking from solo queue, so theoretically each ranked
    player has to have been active at least in the current year of play. 
    
    """
    
    players : list[list[str]] = []
    # League-V4 uses the string queue name for queueId 420 (Ranked Solo/Duo)
    queue = "RANKED_SOLO_5x5"
    headers = {"X-Riot-Token": key}
    
    def fetch_json(url: str):
        while True:
            response = requests.get(url, headers=headers)
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 1))
                time.sleep(retry_after)
                continue
            response.raise_for_status()
            return response.json()
    
    for rank in _ranks:
        rank_players : list[str] = []
        
        if rank in _apex_endpoints:
            url = _PLATFORM_URL + _apex_endpoints[rank].format(queue=queue)
            data = fetch_json(url)
            entries = data.get("entries", [])
            if entries:
                rank_players.append(entries[0]["puuid"])
            time.sleep(0.06)
        else:
            for division in _tier:
                url = _PLATFORM_URL + f"/lol/league/v4/entries/{queue}/{rank.upper()}/{division}"
                entries = fetch_json(url)
                if entries:
                    rank_players.append(entries[0]["puuid"])
                time.sleep(0.06)
                
        players.append(rank_players)
        
    return players

        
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
    
    parser = argparse.ArgumentParser(description="I.N.T., The only int-er predictor you'll ever need")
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
        print(seedPlayers(key))
        
    # Verifies the DB creation
    # cursor = conn.cursor()
    # cursor.execute("SELECT * FROM matches LIMIT 1")
    # headers = [description[0] for description in cursor.description]
    
    # print(headers)
        
    conn.close()