# PhishTraffic

PhishTraffic detects phishing websites using URL, HTML-content, and encrypted
traffic features.

The system extracts 19 URL features, 21 content features, and 102 traffic
features. Random-Forest recursive feature elimination retains 20 traffic
features, which are combined with the URL and content features. A LightGBM
classifier is then trained on the resulting 60 features.

## Files

~~~text
.
├── phishtraffic/
│   ├── capture_pcap.py
│   ├── feature_schema.py
│   ├── feature_extractor_url.py
│   ├── feature_extractor_content.py
│   ├── feature_extractor_traffic.py
│   ├── train_model.py
│   └── predict.py
├── data/
│   ├── phishtraffic_features.csv.gz
│   └── README.md
├── requirements.txt
└── README.md
~~~

## Installation

~~~bash
python -m venv .venv
python -m pip install -r requirements.txt
~~~

## Feature extraction

URL features are extracted from a CSV containing a URL column:

~~~bash
python phishtraffic/feature_extractor_url.py \
  --input data/urls.csv \
  --url-column url \
  --id-column sample_id \
  --output url_features.csv
~~~

Content features are extracted using a manifest containing sample_id, url, and
html_path:

~~~bash
python phishtraffic/feature_extractor_content.py \
  --manifest data/content_manifest.csv \
  --output content_features.csv
~~~

Traffic features are extracted from PCAP or PCAPNG files:

~~~bash
python phishtraffic/feature_extractor_traffic.py \
  --input-dir data/pcaps \
  --recursive \
  --local-prefix 192.168 \
  --output traffic_features.csv
~~~

The optional capture utility records a fixed-duration PCAP using dumpcap or
tcpdump. It does not launch a browser or select a target:

~~~bash
python phishtraffic/capture_pcap.py \
  --interface eth0 \
  --duration 15 \
  --output capture.pcap
~~~

## Model training and prediction

The repository includes the validated feature dataset in compressed CSV form.
It contains pseudonymized identifiers, labels, source categories, site-group
identifiers, and the 142 extracted features.

~~~bash
python phishtraffic/train_model.py \
  --input data/phishtraffic_features.csv.gz \
  --label-column label \
  --output phishtraffic_model.joblib
~~~

~~~bash
python phishtraffic/predict.py \
  --input inference_features.csv \
  --model phishtraffic_model.joblib \
  --id-column sample_id \
  --output predictions.csv
~~~

The repository does not contain live phishing URLs, domains, archived phishing
pages, raw traffic captures, or the paper's evaluation results. Only collect
and process data from systems that you own or are authorized to test.

