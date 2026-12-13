.. Opioid Data Project documentation master file, created by
   sphinx-quickstart on Wed Dec  9 23:32:55 2026.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

Welcome & Introduction
----------------------

This Python package provides an automated and reproducible pipeline for
retrieving, cleaning, and integrating synthetic opioid overdose mortality
data from the Centers for Disease Control and Prevention (CDC) and
unemployment data from the Bureau of Labor Statistics (BLS). It standardizes
observations from two independent data sources into a unified state-year
panel, reducing the need for manual data collection and preprocessing.

The pipeline handles API pagination, geographic harmonization, temporal
aggregation, and data quality considerations, including suppressed and
low-quality mortality observations. Users can execute individual processing
functions or generate the complete panel through a single end-to-end
workflow. The resulting dataset contains annual synthetic opioid mortality
counts, unemployment rates, and missingness indicators, providing a
structured foundation for exploratory analysis and empirical research on
the relationship between economic conditions and opioid mortality.



.. toctree::
   :maxdepth: 2
   :caption: Contents:

   api