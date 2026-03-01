# Field Mapping Spec

## ADT^A01
- PID-3 -> patient.mrn
- PID-5 -> patient.name
- PID-7 -> patient.dob
- PID-8 -> patient.sex

## ORU^R01
- PID-3 -> patient.mrn
- PID-5 -> patient.name
- PID-7 -> patient.dob
- PID-8 -> patient.sex
- OBR-2 -> order.placer
- OBR-3 -> order.filler
- OBR-4 -> order.test_code / order.test_name
- OBX-5 -> result.value
- OBX-6 -> result.units
- OBX-8 -> result.abnormal_flag
