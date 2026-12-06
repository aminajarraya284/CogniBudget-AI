# Data and provenance

## Official challenge dataset

The application and research scripts can read the organizer-provided
`master_environmental_dataset.csv` from:

```text
data/raw/master_environmental_dataset.csv
```

The canonical source is the [MindShift 3.0 organizer folder](https://drive.google.com/drive/folders/1yGnxNMN06pxZGgIQu22h3X6-oS3PShjI).
The official brief and its variable dictionary are provided by the organizers
there. The dataset itself is not copied into this repository.

The local source file must be treated as immutable. The audit opens it for
reading and writes cleaned tables and derived results to a separate output
directory. Missing benchmark values are not imputed. The cleaning and
comparison implementation is in
[`cognibudget/audit.py`](../cognibudget/audit.py), with the reproduction entry
point in [`experiments/reproduce_audit.py`](../experiments/reproduce_audit.py).

## Importing into the app

The Streamlit app accepts the official CSV through its sidebar uploader (up to
100 MB), or reads an authorized local copy from the path above. If neither is
available, it uses the clearly labelled fictional example catalog. The app
shows which source is active.

Uploads are passed to the existing cleaning pipeline via a temporary
server-side file. That file is deleted when loading finishes, including on
validation errors. The uploader holds the selected file in Streamlit session
memory; the app caches only the cleaned data and load report, with a 15-minute
TTL and at most one cached dataset. Uploads are not written into the repository
or published to GitHub.

## Rights and license status

The official brief describes the dataset but does not state a redistribution
license. The team has authorized publication of its own demo/report and
aggregate findings derived from the official data. No separate organizer
authorization document was supplied in the workspace. The raw CSV and
row-level derivatives remain excluded. This repository does not include:

- The original CSV, cleaned CSVs, or transformed feature tables.
- A re-hosted copy of the official variable dictionary.
- External benchmark data or merged datasets.

The scientific report includes aggregate results and team-generated figures
under that release authorization; it does not reproduce raw rows.

The MIT license in this repository applies to project code only. It does not
grant rights to the official dataset, derivatives, or third-party datasets.
The team's release authorization covers only its deliverables and aggregate
findings. Do not add raw datasets, row-level derivatives, or external task
records without separate permission that explicitly covers those files and
public redistribution.

## External data

No external benchmark dataset is included in the application or this
repository. Local research notes mention a separate R2-Bench task validation;
its source files and outputs are not included. Verify the source version,
license, and redistribution terms before publishing any task-level data or
derived result.

## Publication checklist

Before adding any data or data-derived resource, record:

1. The source, exact version, and retrieval date.
2. The applicable license or organizer authorization, including public
   redistribution and derivative-work terms.
3. Whether the artifact is raw, cleaned, transformed, or an aggregate result.
4. The script and parameters that reproduce it.
5. A checksum for each approved file and a check that it contains no secrets
   or personal data.

Until that review is complete, obtain the source from the organizers and
reproduce it locally using the instructions in the main README.
