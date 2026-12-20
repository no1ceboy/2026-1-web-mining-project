window.DEMO_DATA = {
  "cases": [
    {
      "label": "Reviewer A",
      "history": [
        "The Binding of Isaac: Rebirth",
        "Europa Universalis IV",
        "Bloons TD 6",
        "Hearts of Iron IV",
        "Among Us"
      ],
      "recommendations": [
        "Terraria",
        "Team Fortress 2",
        "Garry's Mod",
        "Beat Saber",
        "OMORI",
        "Risk of Rain 2",
        "Hollow Knight",
        "RimWorld",
        "Don't Starve Together",
        "Lethal Company"
      ],
      "target": "Terraria",
      "target_rank": 1,
      "candidate_count": 95
    },
    {
      "label": "Reviewer B",
      "history": [
        "Subnautica: Below Zero",
        "Portal 2",
        "Portal",
        "Counter-Strike 2",
        "The Forest"
      ],
      "recommendations": [
        "Half-Life 2",
        "Grand Theft Auto V Legacy",
        "Subnautica",
        "Sons Of The Forest",
        "ARK: Survival Evolved",
        "Don't Starve Together",
        "Euro Truck Simulator 2",
        "Lethal Company",
        "Terraria",
        "Apex Legends"
      ],
      "target": "Euro Truck Simulator 2",
      "target_rank": 7,
      "candidate_count": 94
    },
    {
      "label": "Reviewer C",
      "history": [
        "The Witcher 3: Wild Hunt",
        "Cyberpunk 2077",
        "Red Dead Redemption 2",
        "Counter-Strike 2"
      ],
      "recommendations": [
        "Grand Theft Auto V Legacy",
        "Assassin's Creed Odyssey",
        "Apex Legends",
        "Assassin's Creed Valhalla",
        "Left 4 Dead 2",
        "ELDEN RING",
        "Terraria",
        "Baldur's Gate 3",
        "Sid Meier's Civilization VI",
        "Valheim"
      ],
      "target": "Battlefield V",
      "target_rank": 27,
      "candidate_count": 96
    }
  ],
  "metrics": {
    "Popularity": {
      "recall_at_10": 0.2438423645320197,
      "recall_at_20": 0.4187192118226601,
      "ndcg_at_10": 0.11166493810244389,
      "ndcg_at_20": 0.15564552756971667
    },
    "Personalized PageRank": {
      "recall_at_10": 0.2660098522167488,
      "recall_at_20": 0.47783251231527096,
      "ndcg_at_10": 0.1261802232980694,
      "ndcg_at_20": 0.17948116652238003
    },
    "LightGCN": {
      "recall_at_10": 0.3694581280788178,
      "recall_at_20": 0.5467980295566502,
      "ndcg_at_10": 0.19145394902780033,
      "ndcg_at_20": 0.23583919221034452
    },
    "RP3β": {
      "recall_at_10": 0.35467980295566504,
      "recall_at_20": 0.5886699507389163,
      "ndcg_at_10": 0.17150914028713596,
      "ndcg_at_20": 0.23032263918455792
    },
    "Collaborative reranker": {
      "recall_at_10": 0.3645320197044335,
      "recall_at_20": 0.5911330049261084,
      "ndcg_at_10": 0.1744919284506453,
      "ndcg_at_20": 0.23164758457226306
    },
    "Review-aware reranker": {
      "recall_at_10": 0.3817733990147783,
      "recall_at_20": 0.6083743842364532,
      "ndcg_at_10": 0.1933071771203571,
      "ndcg_at_20": 0.24986123790554732
    }
  }
};
