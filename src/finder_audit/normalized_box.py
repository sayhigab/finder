"""Exact, bounded decimal geometry shared by Camtrap DP preflight and import."""
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import math
import re

BOX = ("bboxX", "bboxY", "bboxWidth", "bboxHeight")
STATES = ("missing", "partial", "invalid_numeric", "unsupported_precision",
          "nonpositive_extent", "out_of_bounds", "valid")
MAX_TEXT = 256
MAX_DIGITS = 64
MAX_EXPONENT = 128
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def normalized_box(row):
    """Return a mutually exclusive state and exact coordinates if valid.

    No float conversion, tolerance, clamping, or unbounded exponent expansion.
    Missing tokens are handled by the calling profile's CSV reader first.
    """
    values = [row[k] for k in BOX]
    if not any(values):
        return "missing", None
    if not all(values):
        return "partial", None
    if any(len(v)>MAX_TEXT for v in values):
        return "unsupported_precision", None
    if any(NUMBER.fullmatch(v) is None for v in values):
        return "invalid_numeric", None
    try:
        decimals = [Decimal(v) for v in values]
    except InvalidOperation:
        return "invalid_numeric", None
    if any(not v.is_finite() for v in decimals):
        return "invalid_numeric", None
    if any(len(v.as_tuple().digits)>MAX_DIGITS or abs(v.as_tuple().exponent)>MAX_EXPONENT
           for v in decimals):
        return "unsupported_precision", None
    x,y,w,h = coords = tuple(map(Fraction,decimals))
    if min(w,h)<=0:
        return "nonpositive_extent", None
    if min(x,y)<0 or x+w>1 or y+h>1:
        return "out_of_bounds", None
    return "valid", coords


def pixel_box(row, width, height):
    state,coords=normalized_box(row)
    if state!="valid":
        raise ValueError(f"Selected box fails exact normalized bounds/precision: {state}")
    x,y,w,h=coords
    box=(math.floor(x*width),math.floor(y*height),
         math.ceil((x+w)*width),math.ceil((y+h)*height))
    if not (0<=box[0]<box[2]<=width and 0<=box[1]<box[3]<=height):
        raise ValueError("Selected box cannot be represented in image pixels")
    return box
