"""Conversions between Landscape samples and world centimetres."""

def sample_to_cm(sample, location_z_cm, scale_z_cm):
    return float(location_z_cm) + (float(sample) - 32768.0) * float(scale_z_cm) / 128.0

def cm_to_sample(height_cm, location_z_cm, scale_z_cm):
    return 32768.0 + (float(height_cm) - float(location_z_cm)) * 128.0 / float(scale_z_cm)
