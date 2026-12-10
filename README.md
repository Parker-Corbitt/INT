# I.N.T

*The only int-er predictor you'll ever need!*

## Overview

I.N.T. (or Inferred Nexus Theory) predicts the outcome of a League of Legends match based purely on team composition. Team Composition itself is defined as the champions on the team, and their respective class (ex. Tank) and subclass (ex. Drain Tank).
  
## Dataset

Data is pulled from the Riot API via a series of get requests. The process starts by seeding the request process with player names from each rank/division in order to get their corresponding puuids from the `/riot/account/v1/accounts/by-riot-id/{gameName}/{tagLine}` endpoint. Once we have a player's puuid, we can retrieve a set of matches based on that puuid from `/lol/match/v5/matches/by-puuid/{puuid}/ids`, which in turn also contains more player puuids. With this in mind, we can BFS through each unique match, expanding the amount of players we sample for each match we use. Assuming we BFS for 1 starting player from each rank/division and every set contains 9 unique players, 4 iterations of this BFS approach would yield a maximum of 217,332 total unique players. We can use this set of players to sample matches from any point, as long as they have matches played from the time period sampled from.

The following table is constructed from fields within the API responses. Note that remakes, aborted games, or any match containing missing/NULL fields for any column value are filtered out before insertion.

| Match ID (PK) | Queue ID | Average Rank | Creation Time | Duration | Game Version | Patch                      | Participants       | Match Outcome      | Blue [positions by champ ID] | Red [positions by champ ID] |
| ------------- | -------- | ------------ | ------------- | -------- | ------------ | -------------------------- | ------------------ | ------------------ | ---------------- | --------------- |
| string        | int      |   string      | int           | int      | string       | string (from Game Version) | string | 100(blue)/200(red) | ID:int           | ID:int          |

## Data Flow

Due to riot API rate limiting, a static SQLite database is constructed for long term data maintenance. Training sets are queried from this database into parquets, which are converted to tensors during the training step.

``` mermaid
flowchart LR
    api[Riot API] -->
    db["SQLite"] -->
    file["Parquets"] -->
    tens["Tensors"]
```

## Setup

### Riot API Key

Riot API key creation is simple. Simply go to their [developer portal](developer.riotgames.com) and generate your api key. They expire every 24 hours, and are rate limited to 20 requests every second and 100 every 2 minutes. The `data.py` file accounts for this limit when building the database, and as such it does take quite a long time, Hence the existence of the sqlite database in the first place.

### Dependencies

The dependencies are all listed in the `pyproject.toml` file, and can be installed via the following command from project root:

```shell
pip3 install .
```

If you intend alter this project, install with the editable flag:

```shell
pip3 install -e .
```

### Database

In order to construct the default database, run `python3 data.py <API_KEY>` from the project root. Further configuration options can be explore with `python3 data.py --help`

```shell
python3 data.py <Riot_API_KEY>
```

### Training

### Disclaimer

I.N.T. isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
