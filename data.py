import sqlite3



def connectDB(database: str) -> sqlite3.Connection:
    conn = sqlite3.connect(database)
    x = "test"
    conn.execute("""
       CREATE TABLE IF NOT EXISTS games (
           
       )
    """)
    
    return x

def seedPlayers()

if __name__ == "__main__":
    print("Bang")