# Contributing

Two files are made for you. Both are plain text, and one line is a fine pull request.

## Add an app: [ramrent/data/apps.csv](ramrent/data/apps.csv)

    kind,name,match
    app,Slack,slack

- `kind` is `app`, `agent`, `terminal` or `cli`.
- `name` is what the bill shows.
- `match` is the name of the app or program in small letters, without `.app` or `.exe`. Several names go with `|` between them. A part with a `/` in it is compared with the whole path.

Only names in this file can appear in a picture, so please add public apps only.

## Add a price: [ramrent/data/prices.csv](ramrent/data/prices.csv)

    ddr5-eur,EUR,494.46,32,2026-12-07,cheapest new 32 GB DDR5-6000 kit in German shops,https://...

Name, currency, price of the kit, its size in GB, the day you read it, what it is, and a link where others can check it. A new shop price for an old row is welcome too.

## Also useful

- **Your line** for the table in the README: `ram-rent row` prints it.
- **A wrong answer.** Say what the bill said, what is true and how you know.
- **A run on real Linux or Windows.** Nobody has done that yet.

## Rules of the house

- Python 3.9, standard library only. The npm package has no dependencies and no install script.
- Reading is all it does, except the picture and `evict`. `evict` asks first and never forces.
- No price without a date and a link. No number that was not measured.
- Start arguments of programs are never printed or saved.
- Plain sentences. If a sentence made you stop, it is a bug.

## Work on it

```bash
git clone https://github.com/vanthienha199/ram-rent
cd ram-rent
/usr/bin/python3 -m unittest               # all tests, about ten seconds
scripts/ram-rent                           # run it from the folder
python3 scripts/build_release.py --write   # after a change in ramrent/ or main.py
python3 scripts/compare.py                 # compare with other counters of macOS
python3 scripts/snapshot.py                # new reading: data, hero picture, web page
python3 scripts/art.py                     # social picture
python3 scripts/demo.py                    # film, needs ffmpeg
```

`install.sh` holds the checksum of the program, so a test fails after every change until you run the build script. That is on purpose.
