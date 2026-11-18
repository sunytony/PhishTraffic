# Dataset

The file phishtraffic_features.csv.gz contains 12,532 validated samples:

- 7,361 legitimate samples;
- 5,171 phishing-feed-listed samples;
- 19 URL features;
- 21 content features; and
- 102 traffic features.

The first four columns are:

- sample_id: a non-reversible public identifier;
- label: 0 for legitimate and 1 for phishing;
- source: the collection-source category; and
- site_group_id: a non-reversible identifier used to keep related pages
  together.

The remaining 142 columns are the extracted feature values. Empty feature
cells are retained as missing values and are handled by the median imputation
in train_model.py.

These are the archived pages retained after the validation used in the paper.

The dataset does not contain URLs, domains, filenames, HTML, HAR, PCAP, IP
addresses, cookies, or local paths.

~~~python
import pandas as pd

data = pd.read_csv("data/phishtraffic_features.csv.gz")
~~~

