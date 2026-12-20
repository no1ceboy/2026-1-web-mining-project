# ReviewLens demo

Open [index.html](index.html) in a browser. The demo uses saved data and does not
need a server, model download or API key.

The reviewer selector shows three precomputed LightGCN recommendation cases.
The review section displays saved aspect and sentiment examples. The results
chart compares collaborative and review-aware ranking methods on the same test
users. It is an offline research demonstration, not a service that generates
new recommendations.

To regenerate the saved examples from the dataset and benchmark artifacts, install
`requirements.txt` and run `python demo/build_demo_data.py` from the project root.
The builder verifies the example target ranks before writing `data.js`.
