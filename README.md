# I.N.T

*The only int-er predictor you'll ever need!*

## Overview

I.N.T. (or Inferred Nexus Theory) predicts the outcome of a League of Legends match based purely on team composition. Team Composition itself is defined as the champions on the team, and their respective class (ex. Tank) and subclass (ex. Drain Tank).
  
## Dataset

Data is pulled from the Riot API via a series of GET requests. The process starts by seeding player PUUIDs directly from every rank and division using the League-v4 API: `/lol/league/v4/entries/{queue}/{tier}/{division}` for Iron IV through Diamond I (paginating as needed), and `/lol/league/v4/{master,grandmaster,challenger}leagues/by-queue/{queue}` for the apex tiers. For each seeded player, we fetch up to 100 match IDs from `/lol/match/v5/matches/by-puuid/{puuid}/ids`, skip any matches already present in the database, and pull full match details from `/lol/match/v5/matches/{matchId}`. Because each player's rank is already known from the League-v4 seed, we can stratify collection evenly across all 31 rank/divisions and populate each match's rank without spending extra rate-limited requests looking up all 10 participants.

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
