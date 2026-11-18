"""Canonical feature names used by PhishTraffic."""

URL_FEATURES = [
    "kl_divergence",
    "string_entropy",
    "digit_letter_ratio",
    "count_tlds_in_path",
    "count_dashes_in_path",
    "url_length",
    "count_subdomains",
    "is_very_long_hostname",
    "dot_frequency",
    "exclamation_frequency",
    "and_frequency",
    "comma_frequency",
    "hashtag_frequency",
    "dollar_frequency",
    "percent_frequency",
    "count_colons_in_hostname",
    "vowel_consonant_ratio",
    "is_very_short_hostname",
    "has_at_symbol",
]

CONTENT_FEATURES = [
    "Count_internal_link",
    "Count_external_link",
    "Count_empty_links",
    "contains_login_form",
    "style_length",
    "script_length",
    "link_length",
    "comment_length",
    "form_length",
    "total_html_length",
    "has_alarm_window",
    "has_redirect_string",
    "hidden_div_count",
    "disabled_button_count",
    "special_input_count",
    "check_brand_consistency",
    "most_freq_link_brand_count",
    "is_link_brand_consistent",
    "internal_resource_count",
    "external_resource_count",
    "count_url_brand_occurences",
]

TRAFFIC_LINKS = [
    "total_time",
    "downlink_time",
    "uplink_time",
    "total_size",
    "downlink_size",
    "uplink_size",
]

TRAFFIC_STATS = [
    "max",
    "min",
    "mean",
    "mad",
    "std",
    "var",
    "skew",
    "kurtosis",
    "10per",
    "20per",
    "30per",
    "40per",
    "50per",
    "60per",
    "70per",
    "80per",
    "90per",
]

TRAFFIC_FEATURES = [
    f"{link}_{statistic}"
    for link in TRAFFIC_LINKS
    for statistic in TRAFFIC_STATS
]

ALL_FEATURES = URL_FEATURES + CONTENT_FEATURES + TRAFFIC_FEATURES

