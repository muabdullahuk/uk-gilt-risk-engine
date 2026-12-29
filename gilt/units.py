"""Units for public interfaces where a bare float has ambiguous meaning."""
from typing import NewType
BasisPoints=NewType('BasisPoints',float)
DecimalRate=NewType('DecimalRate',float)
NominalGBP=NewType('NominalGBP',float)
PricePer100=NewType('PricePer100',float)
