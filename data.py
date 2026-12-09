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
    Seeds players from each rank/division such that
    a BFS through each match allows for more player
    population. 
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
    print("Bang")