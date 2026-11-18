# Dataset

The file phishtraffic_features.csv.gz contains 28,705 collected samples:

- 16,861 legitimate samples;
- 11,844 phishing samples;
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

The dataset does not contain URLs, domains, filenames, HTML, HAR, PCAP, IP
addresses, cookies, or local paths.

~~~python
import pandas as pd

data = pd.read_csv("data/phishtraffic_features.csv.gz")
~~~

