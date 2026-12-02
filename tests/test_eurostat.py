from lab.eurostat import parse_jsonstat


def test_parse_jsonstat_maps_flat_index_to_dimensions():
    data = {
        "id": ["geo", "time"],
        "size": [2, 3],
        "dimension": {
            "geo": {"category": {"index": {"FR": 0, "DE": 1}}},
            "time": {"category": {"index": {"2021": 0, "2022": 1, "2023": 2}}},
        },
        "value": {"0": 10, "2": 12, "4": 21},
    }
    df = parse_jsonstat(data)
    assert df.to_dict("records") == [
        {"geo": "FR", "time": 2021, "value": 10},
        {"geo": "FR", "time": 2023, "value": 12},
        {"geo": "DE", "time": 2022, "value": 21},
    ]
