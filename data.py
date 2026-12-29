import sqlite3
import requests
import argparse
import json
import logging
import time

logger = logging.getLogger(__name__)

_URL = "https://americas.api.riotgames.com"
_PLATFORM_URL = "https://{platform}.api.riotgames.com"
_REGION_URL = "https://{region}.api.riotgames.com"

_PLATFORM_TO_REGION = {
    "na1": "americas",
    "br1": "americas",
    "la1": "americas",
    "la2": "americas",
    "euw1": "europe",
    "eun1": "europe",
    "tr1": "europe",
    "ru": "europe",
    "me1": "europe",
    "kr": "asia",
    "jp1": "asia",
    "oc1": "sea",
    "ph2": "sea",
    "sg2": "sea",
    "th2": "sea",
    "tw2": "sea",
    "vn2": "sea",
}

_QUEUE_NAME_TO_ID = {
    "RANKED_SOLO_5x5": 420,
    "RANKED_FLEX_SR": 440,
}

_POSITIONS = ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY")


def _riot_get(url: str, key: str, params: dict | None = None, max_retries: int = 5) -> requests.Response:
    """
    Sends a GET request to the Riot API with automatic 429 rate-limit backoff.
    """
    headers = {"X-Riot-Token": key}
    for attempt in range(max_retries):
        response = requests.get(url, params=params, headers=headers, timeout=15)
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 5))
            logger.warning(
                "Rate limited (429). Sleeping %ds before retry (%d/%d)...",
                retry_after + 1,
                attempt + 1,
                max_retries,
            )
            time.sleep(retry_after + 1)
            continue
        response.raise_for_status()
        return response

    raise RuntimeError(f"Exceeded max retries ({max_retries}) due to rate limiting for {url}")

def connectDB(database : str = "int.db") -> sqlite3.Connection:
    """
    Sets up the connection to the DB, while creating the table if it doesn't exist.
    """
    
    if not database.endswith((".db", ".sqlite", ".sqlite3")):
        database = database + ".db"
    
    conn = sqlite3.connect(database)
    conn.execute("""
       CREATE TABLE IF NOT EXISTS matches (
           matchId TEXT,
           queueId INTEGER,
           avgRank TEXT,
           creationTime INTEGER,
           duration INTEGER,
           gameVersion TEXT,
           patch TEXT,
           participants TEXT,
           outcome INTEGER,
           blueTop INTEGER,
           blueJungle INTEGER,
           blueMiddle INTEGER,
           blueBottom INTEGER,
           blueSupport INTEGER,
           redTop INTEGER,
           redJungle INTEGER,
           redMiddle INTEGER,
           redBottom INTEGER,
           redSupport INTEGER,
           PRIMARY KEY( matchId )
       )
    """)
    
    return conn

def seedPlayers(
    key: str,
    players_per_division: int = 50,
    queue: str = "RANKED_SOLO_5x5",
    platform: str = "na1",
) -> dict[str, list[str]]:
    """
    Seeds player PUUIDs from each rank/division via the League-v4 API.

    Args:
        key: Riot API key.
        players_per_division: Max number of player PUUIDs to collect per rank/division.
        queue: Ranked queue type (default: "RANKED_SOLO_5x5").
        platform: Platform routing value, e.g. "na1", "euw1", "kr".

    Returns:
        A dict mapping each rank label (e.g. "IRON IV", "GOLD II", "MASTER")
        to a list of unique player PUUIDs.
    """
    base_url = _PLATFORM_URL.format(platform=platform)

    l_tiers = [
        "IRON",
        "BRONZE",
        "SILVER",
        "GOLD",
        "PLATINUM",
        "EMERALD",
        "DIAMOND",
    ]

    h_tiers = {
        "MASTER": "masterleagues",
        "GRANDMASTER": "grandmasterleagues",
        "CHALLENGER": "challengerleagues",
    }

    divisions = ["IV", "III", "II", "I"]

    seeded: dict[str, list[str]] = {}
    logger.info(
        "Seeding players (platform=%s, queue=%s, target=%d/division)...",
        platform,
        queue,
        players_per_division,
    )

    # Seed IRON IV through DIAMOND I
    for tier in l_tiers:
        for division in divisions:
            rank_label = f"{tier} {division}"
            puuids: list[str] = []
            seen: set[str] = set()
            page = 1

            while len(puuids) < players_per_division:
                url = f"{base_url}/lol/league/v4/entries/{queue}/{tier}/{division}"
                response = _riot_get(url, key, params={"page": page})
                entries = response.json()

                if not entries:
                    break

                for entry in entries:
                    puuid = entry.get("puuid")
                    if puuid and puuid not in seen:
                        seen.add(puuid)
                        puuids.append(puuid)
                        if len(puuids) >= players_per_division:
                            break

                page += 1
                time.sleep(0.06)  # Stay under 20 req/sec burst limit

            seeded[rank_label] = puuids
            logger.info("Seeded %-12s: %d players", rank_label, len(puuids))

    # Seed MASTER, GRANDMASTER, CHALLENGER
    for tier, endpoint in h_tiers.items():
        url = f"{base_url}/lol/league/v4/{endpoint}/by-queue/{queue}"
        response = _riot_get(url, key)
        entries = response.json().get("entries", [])

        puuids = []
        seen = set()
        for entry in entries:
            puuid = entry.get("puuid")
            if puuid and puuid not in seen:
                seen.add(puuid)
                puuids.append(puuid)
                if len(puuids) >= players_per_division:
                    break

        seeded[tier] = puuids
        logger.info("Seeded %-12s: %d players", tier, len(puuids))
        time.sleep(0.06)

    total_players = sum(len(p) for p in seeded.values())
    logger.info("Finished seeding %d total players across %d ranks.", total_players, len(seeded))
    return seeded

def _parse_match(match_data: dict, avg_rank: str) -> tuple | None:
    """
    Validates and extracts a DB row tuple from a Match-v5 payload.
    Returns None if the match is a remake, aborted, or missing required fields.

    Args:
        match_data: Match-v5 payload
        avg_rank: Average rank of the match
    
    Returns:
        Tuple of match data or None if the match is invalid
    """
    metadata = match_data.get("metadata") or {}
    info = match_data.get("info") or {}

    if info.get("endOfGameResult") != "GameComplete":
        return None

    match_id = metadata.get("matchId")
    participant_puuids = metadata.get("participants")
    queue_id = info.get("queueId")
    creation_time = info.get("gameCreation")
    duration = info.get("gameDuration")
    game_version = info.get("gameVersion")
    participants = info.get("participants") or []
    teams = info.get("teams") or []

    # Filter remakes / aborted / short games
    if duration is None or duration < 300:
        return None
    if len(participants) != 10 or not participant_puuids or len(participant_puuids) != 10:
        return None
    if any(p.get("gameEndedInEarlySurrender") for p in participants):
        return None

    # Extract patch (major.minor) from gameVersion
    if not isinstance(game_version, str):
        return None
    version_parts = game_version.split(".")
    if len(version_parts) < 2:
        return None
    patch = f"{version_parts[0]}.{version_parts[1]}"

    # Determine winning team: 100 (blue) or 200 (red)
    winners = [t.get("teamId") for t in teams if t.get("win") is True and t.get("teamId") in (100, 200)]
    if len(winners) != 1:
        return None
    outcome = winners[0]

    # Map each team's 5 positions -> championId
    blue: dict[str, int] = {}
    red: dict[str, int] = {}
    for p in participants:
        team_id = p.get("teamId")
        pos = p.get("teamPosition")
        champ_id = p.get("championId")
        if pos not in _POSITIONS or not isinstance(champ_id, int):
            return None

        target = blue if team_id == 100 else red if team_id == 200 else None
        if target is None or pos in target:
            return None
        target[pos] = champ_id

    if len(blue) != 5 or len(red) != 5:
        return None

    row = (
        match_id,
        queue_id,
        avg_rank,
        creation_time,
        duration,
        game_version,
        patch,
        json.dumps(participant_puuids),
        outcome,
        blue["TOP"],
        blue["JUNGLE"],
        blue["MIDDLE"],
        blue["BOTTOM"],
        blue["UTILITY"],
        red["TOP"],
        red["JUNGLE"],
        red["MIDDLE"],
        red["BOTTOM"],
        red["UTILITY"],
    )

    if any(val is None or val == "" for val in row):
        return None

    return row


def getMatches(
    key: str,
    seeded: dict[str, list[str]],
    platform: str = "na1",
    queue: str = "RANKED_SOLO_5x5",
    limit_per_rank: int = 3000,
    matches_per_player: int = 20,
    match_db: sqlite3.Connection | None = None,
) -> None:
    """
    From the players provided, get matches from each and populate
    a matches table in a SQLite database.

    Args:
        key: Riot API Key
        seeded: Dictionary of ranks to a list of player PUUIDs for that rank
        platform: Platform to pull from (default: na1)
        queue: Queue to pull from (default: RANKED_SOLO_5x5)
        limit_per_rank: Limit of matches to pull per rank (default: 3000)
        matches_per_player: Limit of matches to pull per player (default: 20)
        match_db: Optional database connection to use (default: None)
    
    Returns:
        None
    """
    region = _PLATFORM_TO_REGION.get(platform.lower(), platform.lower())
    base_url = _REGION_URL.format(region=region)

    if isinstance(queue, int):
        queue_id = queue
    elif queue in _QUEUE_NAME_TO_ID:
        queue_id = _QUEUE_NAME_TO_ID[queue]
    else:
        raise ValueError(f"Unsupported queue '{queue}'. Expected an int queue ID or one of {list(_QUEUE_NAME_TO_ID)}.")

    owns_db = match_db is None
    conn = connectDB() if owns_db else match_db

    insert_sql = """
        INSERT OR IGNORE INTO matches (
            matchId, queueId, avgRank, creationTime, duration,
            gameVersion, patch, participants, outcome,
            blueTop, blueJungle, blueMiddle, blueBottom, blueSupport,
            redTop, redJungle, redMiddle, redBottom, redSupport
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    try:
        cursor = conn.cursor()
        seen_matches: set[str] = {
            row[0] for row in cursor.execute("SELECT matchId FROM matches")
        }
        logger.info(
            "Starting match fetch (region=%s, queue=%d, limit_per_rank=%d, matches_per_player=%d, existing_db_matches=%d)",
            region,
            queue_id,
            limit_per_rank,
            matches_per_player,
            len(seen_matches),
        )

        total_inserted = 0
        total_ranks = len(seeded)

        for rank_idx, (rank_label, puuids) in enumerate(seeded.items(), start=1):
            inserted_for_rank = 0
            skipped_dupes = 0
            skipped_invalid = 0
            logger.info(
                "[%d/%d] Fetching matches for %s (%d seeded players)...",
                rank_idx,
                total_ranks,
                rank_label,
                len(puuids),
            )

            for player_idx, puuid in enumerate(puuids, start=1):
                if inserted_for_rank >= limit_per_rank:
                    break

                # Fetch up to `matches_per_player` match IDs (paginating in chunks of 100)
                match_ids: list[str] = []
                start = 0
                while len(match_ids) < matches_per_player:
                    count = min(100, matches_per_player - len(match_ids))
                    ids_url = f"{base_url}/lol/match/v5/matches/by-puuid/{puuid}/ids"
                    resp = _riot_get(
                        ids_url,
                        key,
                        params={"queue": queue_id, "start": start, "count": count},
                    )
                    batch = resp.json()
                    time.sleep(0.06)

                    if not batch:
                        break
                    match_ids.extend(batch)
                    if len(batch) < count:
                        break
                    start += len(batch)

                for match_id in match_ids:
                    if inserted_for_rank >= limit_per_rank:
                        break
                    if match_id in seen_matches:
                        skipped_dupes += 1
                        continue

                    seen_matches.add(match_id)
                    match_url = f"{base_url}/lol/match/v5/matches/{match_id}"
                    try:
                        match_resp = _riot_get(match_url, key)
                    except requests.HTTPError as exc:
                        if exc.response is not None and exc.response.status_code == 404:
                            logger.debug("Match %s not found (404); skipping.", match_id)
                            skipped_invalid += 1
                            continue
                        raise
                    time.sleep(0.06)

                    row = _parse_match(match_resp.json(), rank_label)
                    if row is None:
                        skipped_invalid += 1
                        continue

                    cursor.execute(insert_sql, row)
                    if cursor.rowcount > 0:
                        inserted_for_rank += 1
                        total_inserted += 1

                conn.commit()
                if player_idx % 5 == 0 or inserted_for_rank >= limit_per_rank:
                    logger.info(
                        "  %s progress: player %d/%d | inserted %d/%d (dupes=%d, filtered=%d)",
                        rank_label,
                        player_idx,
                        len(puuids),
                        inserted_for_rank,
                        limit_per_rank,
                        skipped_dupes,
                        skipped_invalid,
                    )

            logger.info(
                "[%d/%d] Finished %s: inserted %d matches (dupes=%d, filtered=%d)",
                rank_idx,
                total_ranks,
                rank_label,
                inserted_for_rank,
                skipped_dupes,
                skipped_invalid,
            )

        logger.info("Match collection complete. Total new matches inserted: %d", total_inserted)
    finally:
        if owns_db:
            conn.close()
    

        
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
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    parser = argparse.ArgumentParser(description="I.N.T., The only inter predictor you'll ever need")
    parser.add_argument("-k", "--key", type=str, required=True, help="Your Riot API key. These expire every 24 hours, so make sure yours is good if your requests are failing.")
    parser.add_argument("-d", "--database", type=str, required=False, help="Override for the default database name. Use if you want to create a second database.")
    parser.add_argument("-t", "--test", action="store_true", help="Test a basic preformed request with the passed key, printing the result.")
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
        conn.close()
        exit(0)
        
    # Verifies the DB creation
    # cursor = conn.cursor()
    # cursor.execute("SELECT * FROM matches LIMIT 1")
    # headers = [description[0] for description in cursor.description]
    
    # print(headers)

    players = seedPlayers(key)
    getMatches(key, players, match_db=conn)
        
    conn.close()