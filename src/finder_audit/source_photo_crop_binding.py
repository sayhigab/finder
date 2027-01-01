"""Verify native crop provenance before source-backed developmental upload."""
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_rights_hold as rights
from . import source_photo_components as components


def source_policy(root, registry, registry_pin, hold_file, hold_pin, source_pin, crop_pin):
    """Read only pinned metadata; do not decode an identity on rights hold."""
    if registry == hold_file:
        r.fail("Distinct registry and rights hold required")
    with v._root_fd(root) as fd:
        obj = r.read_input(fd, registry, registry_pin, r.REGISTRY)
        raw = v._private_read(fd, hold_file, rights.MAX_JSON, "rights hold manifest")
        v._pin(raw, hold_pin, "rights hold manifest")
        held = rights.read_holds(raw, registry_pin, obj["rows"])
        linked = rights.linked_digital_tokens(obj["rows"], held)
        if any(row["record_id"] in linked and row["sha256"] in (source_pin,crop_pin) for row in obj["rows"]):
            r.fail("Source or crop matches a declared held digital identity")
        r.reject_source_taxon_conflict(obj["rows"], source_pin, crop_pin)
        crop_ids={row["record_id"] for row in obj["rows"] if row["sha256"]==crop_pin}
        source_component={row["record_id"] for row in components.related(obj["rows"],source_pin)}
        if crop_ids-source_component:
            r.fail("Registered crop identity is not linked to the declared source component")
        # An affirmative upload declaration must not erase the historical
        # context label of a known documentary photograph.
        context_tokens={row["record_id"] for row in obj["rows"]
                       if row["modality"] in r.CONTEXT_MODALITIES}
        context_aliases=rights.linked_digital_tokens(obj["rows"],context_tokens)
        return any(row["sha256"] in (source_pin,crop_pin) and row["record_id"] in context_aliases
                   for row in obj["rows"])


def native_box(box, width, height):
    if (not isinstance(box, (tuple,list)) or len(box)!=4 or any(type(x) is not int for x in box)
            or not (0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height)):
        r.fail("Invalid half-open native source rectangle")
    return tuple(box)


def verify_pixels(raw, source_raw, source_pin, source_rect):
    """Exact decoded oriented RGB crop, never resize or recompress to match."""
    for data in (raw,source_raw):
        if type(data) is not bytes or not 0<len(data)<=h.MAX_IMAGE_BYTES:
            r.fail("Bounded source and crop bytes required")
    v._pin(source_raw,source_pin,"source original")
    source = v._image(source_raw)
    crop = v._image(raw)
    rect = native_box(source_rect,*source.size)
    expected=source.crop(rect)
    if crop.size!=expected.size or crop.tobytes()!=expected.tobytes():
        r.fail("Crop does not equal the declared native source rectangle")
    return source.size,crop.size,rect


def map_focal(box, source_size, crop_size, rect):
    """Map crop-local normalized box into original; enforce exact native floor."""
    if (not isinstance(box,(tuple,list)) or len(box)!=4 or any(type(x) is not int for x in box)
            or not (0<=box[0]<box[2]<=1000 and 0<=box[1]<box[3]<=1000)):
        r.fail("Invalid normalized crop focal box")
    w,z=crop_size;sw,sh=source_size
    x0=rect[0]+box[0]*w//1000;y0=rect[1]+box[1]*z//1000
    x1=rect[0]+(box[2]*w+999)//1000;y1=rect[1]+(box[3]*z+999)//1000
    # Check the native rectangle BEFORE normalizing outwards: rounding
    # must not turn a near-threshold failure into a pass.
    if (x1-x0<160 or y1-y0<90 or 20*(x1-x0)*(y1-y0)<sw*sh):
        return None
    return (1000*x0//sw,1000*y0//sh,(1000*x1+sw-1)//sw,(1000*y1+sh-1)//sh)
