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

## Rights and license status

The official brief describes the dataset but does not state a redistribution
license. The local delivery validation also records that redistribution of
the dataset-derived observations and demo media has not been authorized.
Therefore this repository does not include:

- The original CSV, cleaned CSVs, or transformed feature tables.
- A re-hosted copy of the official variable dictionary.
- Result tables, plots, or other dataset-derived artifacts.
- External benchmark data or merged datasets.

The MIT license in this repository applies to project code only. It does not
grant rights to the official dataset, derivatives, or third-party datasets.
Do not add these resources until written permission explicitly covers the
specific files and public redistribution.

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
