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
    "LightGCN": {
      "recall_at_10": 0.3694581280788178,
      "ndcg_at_10": 0.19145394902780033,
      "recall_at_20": 0.5467980295566502,
      "ndcg_at_20": 0.23583919221034452
    },
    "Rule-based opinions": {
      "recall_at_10": 0.37520525451559933,
      "ndcg_at_10": 0.1945706642275132,
      "recall_at_20": 0.5467980295566502,
      "ndcg_at_20": 0.23760815961899162
    },
    "DeBERTa opinions": {
      "recall_at_10": 0.35303776683087024,
      "ndcg_at_10": 0.18430346747471407,
      "recall_at_20": 0.541871921182266,
      "ndcg_at_20": 0.23182733603740888
    },
    "Popularity": {
      "recall_at_10": 0.2438423645320197,
      "ndcg_at_10": 0.11166493810244389,
      "recall_at_20": 0.4187192118226601,
      "ndcg_at_20": 0.15564552756971667
    },
    "Personalized PageRank": {
      "recall_at_10": 0.2660098522167488,
      "ndcg_at_10": 0.1261802232980694,
      "recall_at_20": 0.47783251231527096,
      "ndcg_at_20": 0.17948116652238003
    }
  },
  "coverage": {
    "rule": {
      "covered_users": 166,
      "eligible_users": 406,
      "covered_pairs": 15121,
      "eligible_pairs": 37225,
      "fallback_share": 0.5937944929482875
    },
    "deberta": {
      "covered_users": 125,
      "eligible_users": 406,
      "covered_pairs": 11395,
      "eligible_pairs": 37225,
      "fallback_share": 0.6938885157824043
    }
  },
  "extraction": {
    "model": "yangheng/deberta-v3-base-end2end-absa",
    "model_revision": "23e6d43431a5f96d8a7b7b9721d59bbda30cc63d",
    "reviews": 1847,
    "chunks": 14305,
    "raw_terms": 11328,
    "mapped_terms": 2318,
    "unmapped_terms": 8982,
    "ambiguous_terms": 28,
    "elapsed_seconds": 2804.25,
    "device": "-1",
    "torch": "2.11.0+cpu",
    "input_sha256": "0fe36cb8216da7119a64638f29817753fb506062f829bb5511af4aea9feb721c",
    "review_ids_sha256": null,
    "note": "Term mapping via existing cues; not human-validated."
  }
};
