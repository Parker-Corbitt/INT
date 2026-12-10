import sqlite3
import requests

def connectDB(database: str) -> sqlite3.Connection:
    """
    Sets up the connection to the DB
    """
    conn = sqlite3.connect(database)
    conn.execute("""
       CREATE TABLE IF NOT EXISTS games (
           
       )
    """)
    
    return conn

def seedPlayers() -> list[int]:
    """
    Seeds players from each rank/division.
    BFS through each match allows for more player population. 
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

if __name__ == "__main__":
    """
    From the match endpoint, participants are listed as PUUIDS, so usernames aren't necessary after the first couple
    endOfGameResult - should be filtered out if the game was terminated/someone afk'ed (900 seconds or less)
    gameEndTimestamp - add max time played of any participant to gameStartTimeStamp
    queue-id - 
    gameEndedInSurrender - game ended in a surrender after 15
    teamId - 100 for blue, 200 for red
    ChampionID - as it says
        ChampionTransform for Kayn
    ChampionName
    """
    print("Bang")