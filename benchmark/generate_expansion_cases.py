"""Generate the 36 real-world-style expansion cases byte-for-byte.

Case contents are embedded as base64 because some cases are intentionally
non-UTF-8 (Latin-1, NUL byte); this keeps every repository file UTF-8 while
recreating the original bytes exactly. SHA-256 is verified on generation.

Run from repo root:  python3 benchmark/generate_expansion_cases.py
"""
import base64
import hashlib
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "expansion_cases"

# filename: (sha256, base64 contents)
CASES = {
    "rw_01.csv": ("8d7a475ff52bf3f88f8615354a6ed7fad13bedbc19b1cf8cf192c80dd6fe5a13", "Y3VzdG9tZXJfaWQsbmFtZSxlbWFpbCxwaG9uZQowMDEyMywgUHJpeWEgU2hhcm1hICxwcml5YUBleGFtcGxlLmNvbSwrOTEgOTg3NjUgNDMyMTAKMDA0NTYsUmFodWwgVmVybWEscmFodWxAZXhhbXBsZS5jb20sKzkxIDkxMjM0IDU2Nzg5Cg=="),
    "rw_02.csv": ("110b2aaeb1a13f19988b939c48de1472015799ae9870471b444a6e86de5a32e0", "Y3VzdG9tZXJfaWQsbmFtZSxlbWFpbAoxLEFzaGEsYXNoYUBleGFtcGxlLmNvbQoyLEJhZCBFbWFpbCxub3QtYW4tZW1haWwK"),
    "rw_03.csv": ("8147f4877fc54374b98df1b2cee4c18640ba6a2dfc5249ddd038a746c20cb2e6", "aW52b2ljZV9pZCxhbW91bnQsY3VycmVuY3kKSU5WLTEsIuKCuTEsMjUwLjAwIixJTlIKSU5WLTIsIuKCuTIsMDAwLjAwIixJTlIK"),
    "rw_04.csv": ("04dbc597e738b2443800ff006efed16a3b6d2f268cd6633c400c249021a43f8b", "aW52b2ljZV9pZCxhbW91bnQKSU5WLTEs4oK5MTAwCklOVi0yLCQxMDAK"),
    "rw_05.csv": ("8fc40f01e0b768f57badde343ebef4be7407a5a1ef87126c1022f271ad9b27eb", "ZGF0ZSxhbW91bnQKMjAyNi0wMS0wNSwxMDAKMDUvMDEvMjAyNiwyMDAK"),
    "rw_06.csv": ("6b1b07f1a506d1c0aece39391a07d80cef4519d22c5263862493fb64b76b72a8", "ZW1wbG95ZWVfaWQsbmFtZSxhZ2UKRTEsTWVlcmEsMjkKRTIsT2xkIFJlY29yZCwyNDAK"),
    "rw_07.csv": ("cc2603afb303b8143c57ba496cd03def731e409cc64bce8808469c854db3c4b9", "ZW1wbG95ZWVfaWQsbmFtZSxqb2luZWQKRTEsTWVlcmEsMjAyNC0wNi0wMQpFMixBcmp1biwyMDI2LTA1LTE1Cg=="),
    "rw_08.csv": ("ea77a272fe1d32fcd1cbe000af1b1b531c18dc01c371f140d0f24593a8959ec1", "b3JkZXJfaWQsc2t1LHF1YW50aXR5LHByaWNlCk8xLFNLVS0wMDEsMiw0OTkuMDAKTzIsU0tVLTAwMiwxLDEyOTkuMDAKVG90YWwsLDMsMjI5Ny4wMAo="),
    "rw_09.csv": ("ca3c4d0f5452fb55c1a1d308075347d155f6e80fbd04f33962a7d09b1630a25d", "b3JkZXJfaWQ7cHJvZHVjdDtwcmljZQpPMTsiVGVhOyBHcmVlbiI7Mjk5Ck8yO0NvZmZlZTs0OTkK"),
    "rw_10.csv": ("842b06fa64a6d59095e9b80e22b6721c5724e1f4532fbf069447afebcb113fac", "dGltZXN0YW1wCWxldmVsCW1lc3NhZ2UKMjAyNi0wMS0wMVQxMDowMDowMAlJTkZPCXN0YXJ0ZWQKMjAyNi0wMS0wMVQxMDowMTowMAlFUlJPUglmYWlsZWQJd2l0aCB0YWIK"),
    "rw_11.csv": ("8da84a464e77a25758de8593fd7cd8b9d69ee6c3c646cfdb3c0597fdbf151a70", "dGltZXN0YW1wLGxldmVsLG1lc3NhZ2UKMjAyNi0wMS0wMVQxMDowMDowMCxJTkZPLCJzdGFydGVkLCBvayIKMjAyNi0wMS0wMVQxMDowMTowMCxFUlJPUiwiZmFpbGVkLCByZXRyeSIK"),
    "rw_12.csv": ("6d283aead8b73133cb2eae650061bf13a8fe5461b7b8d0d44d34f3f04f5d2fe7", "cGF0aWVudF9pZCxhZ2Usc2NvcmUKUDEsNDUsODguNQpQMiw1MixOYU4K"),
    "rw_13.csv": ("6928f257c3665ffe9672589abaadfa660d524e81b5334b9d897d6e6a03964194", "cGF0aWVudF9pZCxsYXRpdHVkZSxsb25naXR1ZGUKUDEsMTguNTIsNzMuODUKUDIsOTUuMDAsNzMuODUK"),
    "rw_14.csv": ("21fcf6ef677067acafe1a6392d6ea36c54ffc5e3ac146e528ac8a67b022a1dc0", "c3R1ZGVudF9pZCxuYW1lLHNjb3JlClMwMDEsQXNoYSw5MSUKUzAwMixSYXZpLDguNWUxCg=="),
    "rw_15.csv": ("3c4ef08eff0bc8130e5b9d015bc9cc770e76c08755a89e85028336c4492128bd", "c3R1ZGVudF9pZCxuYW1lLHNjb3JlClMwMDEsQXNoYSxJbmZpbml0eQo="),
    "rw_16.csv": ("329bf22736ad610725ff638b369eab7a4cf52657d074a00791848be90654b557", "dGlja2V0X2lkLHN1YmplY3Qsc3RhdHVzClQxLCJMb2dpbiwgYnJva2VuIixvcGVuClQyLD1IWVBFUkxJTksoImh0dHA6Ly9iYWQiKSxvcGVuCg=="),
    "rw_17.csv": ("f2db6ca79e57ee49ebfb339500ebe9f9b42fb52ef3be4558e1b5ec7f4d9f0620", "IyBleHBvcnRlZCBmcm9tIGhlbHBkZXNrCnRpY2tldF9pZCxzdWJqZWN0ClQxLExvZ2luCg=="),
    "rw_18.csv": ("784ddd865b745d882aa858f4accd03f79959991d5be65f076ce33d4460e6fa50", "c2t1LHdhcmVob3VzZSxxdWFudGl0eQpTS1UxLFB1bmUsMTAKU0tVMSxQdW5lLDEwCg=="),
    "rw_19.csv": ("3dac5fd1e1ee5a7075be159876e34da215757fc0faca06aa31d28393e044e589", "c2t1LHdhcmVob3VzZSxxdWFudGl0eQpTS1UxLFB1bmUsMTAKc2t1LHdhcmVob3VzZSxxdWFudGl0eQpTS1UyLE11bWJhaSw1Cg=="),
    "rw_20.csv": ("fdb176c32d76c0ed7f3633aa50baacb0f1e145793519a78eee77e72291581814", "YWNjb3VudF9pZCxiYWxhbmNlCkEwMDEsIigxLDI1MC4wMCkiCkEwMDIsIjIsNTAwLjAwIgo="),
    "rw_21.csv": ("55808bab903be6a02b5f058cbd6aeccec8e2416d7df6a63a7077a239ccebe886", "YWNjb3VudF9pZCxiYWxhbmNlCkEwMDEsbm90LWEtbnVtYmVyCg=="),
    "rw_22.csv": ("638d47e08a6514c9555a5168fca4bda17cc20c219288ad8588dc7162fa2f1b24", "aWQsbmFtZSxub3RlcwoxLEFzaGEsInsiInRpZXIiIjoiImdvbGQiIiwiImNpdHkiIjoiIlB1bmUiIn0iCg=="),
    "rw_23.csv": ("758ed48da0cd7861069c90562c6285d3d024292a624c82f350e8b4b12b09fe65", "aWQsbmFtZSxuYW1lCjEsQXNoYSxTaGFybWEK"),
    "rw_24.csv": ("78b9b2a3449edd5e508bb77dc09af8fd445004893d3d10ccc9a38de9008133fa", "aWQsIE5hbWUgLG5hbWUKMSxBc2hhLFNoYXJtYQo="),
    "rw_25.csv": ("ee62fcae4c4cf7fba9f146062cc7134bccedc4f06b58529676050a01c8341ade", "aWR8bmFtZXxjaXR5CjF8QXNoYXxQdW5lCjJ8UmF2aXxNdW1iYWkK"),
    "rw_26.csv": ("53e3713c90ae5ab4c82b87584a8b2b8b14dc079fc441ab3749903a8355458185", "aWR8fG5hbWV8fGNpdHkKMXx8QXNoYXx8UHVuZQo="),
    "rw_27.csv": ("3c3d5216cf9e53d7f89727b65945979f83af986a5666f6ebac2112b53464dfc3", "aWQsbmFtZSxjaXR5CjEsQXNoYSxQdW5lCjIJUmF2aQlNdW1iYWkK"),
    "rw_28.csv": ("19fb84a379994678f94a8735ad3f0bf664be9ea6ac4bd5fd2af6666754074385", "aWQsbmFtZSxub3RlCjEsQXNoYSwibGluZSBvbmUKbGluZSB0d28iCjIsUmF2aSxvawo="),
    "rw_29.csv": ("814249aaa56f9c0b76390f7247f1170b6430c29359baf095e406cb0d184b1f6d", "aWQsbmFtZSxub3RlCjEsQXNoYSwidW5jbG9zZWQKMixSYXZpLG9rCg=="),
    "rw_30.csv": ("19eb7c3ff16e0f17fe546b21693e822877b4d0cbc7e261ffaf1d7c422ea9c8a9", "aWQsbmFtZQoxLEpvc+kK"),
    "rw_31.csv": ("9d93a835035128e9d98c4a8cec1e654883b26b3a7fc2bf59ccf871d8c14331b6", "aWQsbmFtZQoxLEFzaGEACg=="),
    "rw_32.csv": ("b336ee5d978f345054d33bf30436ea511efd2c5091e52b7de29054c2b4701d79", "77u/aWQsbmFtZQoxLEFzaGEK"),
    "rw_33.csv": ("b9930c951a517fc32dd1182f9f4c101f002ca241813349a778b2204c90b587e6", "aWQsbmFtZQoKMSxBc2hhCgoyLFJhdmkK"),
    "rw_34.csv": ("6c7de7fb1e42553f14ea728e06cf1eef2952a6f71196daf0aa4069b90a4dcf8d", "MSxBc2hhLFB1bmUKMixSYXZpLE11bWJhaQo="),
    "rw_35.csv": ("8d1d8348c6c5b94a178e1d8c73e3b6e0ccc20654dc38c7fbd301e61e63979436", "aWQsbmFtZSxwaG9uZQoxLEFzaGEsMDAxMjM0NTY3OAoyLFJhdmksKzkxLTk4NzY1LTQzMjEwCg=="),
    "rw_36.csv": ("ce1b9c0f8fd4139920f0bee8a1b3b4315568098e89566c682324382ef3c87f1e", "aWQsbmFtZSxhbW91bnQKMSxBc2hhLE5BCjIsUmF2aSwtCjMsTWVlcmEsbnVsbAo="),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (digest, encoded) in CASES.items():
        data = base64.b64decode(encoded)
        actual = hashlib.sha256(data).hexdigest()
        if actual != digest:
            raise SystemExit(f"hash mismatch for {name}: {actual} != {digest}")
        (OUT / name).write_bytes(data)
    print(f"Wrote {len(CASES)} expansion cases to {OUT} (sha256 verified)")


if __name__ == "__main__":
    main()
