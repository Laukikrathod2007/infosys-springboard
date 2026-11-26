"""Small synthetic DICOM fixtures for API workflow tests."""

from io import BytesIO

import numpy as np
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid


def make_test_dicom_bytes() -> bytes:
    meta = FileMetaDataset()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    dataset = FileDataset(None, {}, file_meta=meta, preamble=b"\0" * 128)
    dataset.SOPClassUID = SecondaryCaptureImageStorage
    dataset.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    dataset.PatientName = "Synthetic^Test"
    dataset.PatientID = "synthetic-original-id"
    dataset.PatientBirthDate = "19700101"
    dataset.PatientAddress = "1 Private Street"
    dataset.InstitutionName = "Synthetic Test Hospital"
    dataset.Modality = "CT"
    dataset.Rows = 64
    dataset.Columns = 64
    dataset.SamplesPerPixel = 1
    dataset.PhotometricInterpretation = "MONOCHROME2"
    dataset.BitsAllocated = 16
    dataset.BitsStored = 16
    dataset.HighBit = 15
    dataset.PixelRepresentation = 0
    image = np.zeros((64, 64), dtype=np.uint16)
    image[8:56, 30:34] = 120
    dataset.PixelData = image.tobytes()
    output = BytesIO()
    dataset.save_as(output, write_like_original=False)
    return output.getvalue()
