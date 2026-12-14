"""IPFS client supporting Pinata API with deterministic Local IPFS fallback.

Supports uploading and retrieving 3 required asset types:
- PDF reports
- PNG chart images
- JSON metadata
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests


@dataclass(frozen=True)
class IPFSUploadResult:
    cid: str
    filename: str
    data_type: str  # "pdf" | "png" | "json"
    size_bytes: int
    backend: str  # "pinata" | "local_ipfs"
    gateway_url: str


class IPFSClient:
    """Unified IPFS client using Pinata when PINATA_JWT is set, else local CID store."""

    PINATA_FILE_ENDPOINT = "https://api.pinata.cloud/pinning/pinFileToIPFS"

    def __init__(
        self,
        local_store_dir: Path | str | None = None,
        pinata_jwt: str | None = None,
        pinata_gateway: str | None = None,
    ) -> None:
        root_dir = Path(__file__).resolve().parent.parent.parent
        self.local_store_dir = Path(local_store_dir) if local_store_dir else root_dir / "data" / "ipfs_local"
        self.local_store_dir.mkdir(parents=True, exist_ok=True)
        self.pinata_jwt = (pinata_jwt if pinata_jwt is not None else os.getenv("PINATA_JWT", "")).strip()
        self.pinata_gateway = (
            pinata_gateway
            if pinata_gateway is not None
            else os.getenv("PINATA_GATEWAY", "https://gateway.pinata.cloud/ipfs")
        ).rstrip("/")

    @property
    def mode(self) -> str:
        return "pinata" if self.pinata_jwt else "local_ipfs"

    @staticmethod
    def _compute_local_cid(content: bytes) -> str:
        """Create a deterministic IPFS-style CIDv1/Qm-prefixed content identifier."""
        digest = hashlib.sha256(content).hexdigest()
        return f"QmLocal{digest[:38]}"

    def upload_bytes(
        self,
        content: bytes,
        filename: str,
        data_type: str,
        metadata: dict[str, Any] | None = None,
    ) -> IPFSUploadResult:
        """Upload raw bytes (PDF, PNG, JSON, or encrypted envelope) to IPFS."""
        if not content:
            raise ValueError("Cannot upload empty content to IPFS.")

        if self.pinata_jwt:
            headers = {"Authorization": f"Bearer {self.pinata_jwt}"}
            files = {"file": (filename, content)}
            data: dict[str, str] = {}
            if metadata:
                data["pinataMetadata"] = json.dumps({"name": filename, "keyvalues": metadata})
            resp = requests.post(
                self.PINATA_FILE_ENDPOINT,
                headers=headers,
                files=files,
                data=data,
                timeout=30,
            )
            resp.raise_for_status()
            cid = resp.json()["IpfsHash"]
            return IPFSUploadResult(
                cid=cid,
                filename=filename,
                data_type=data_type,
                size_bytes=len(content),
                backend="pinata",
                gateway_url=f"{self.pinata_gateway}/{cid}",
            )

        # Deterministic Local IPFS fallback
        cid = self._compute_local_cid(content)
        blob_path = self.local_store_dir / f"{cid}.bin"
        meta_path = self.local_store_dir / f"{cid}.meta.json"
        blob_path.write_bytes(content)
        meta_payload = {
            "cid": cid,
            "filename": filename,
            "data_type": data_type,
            "size_bytes": len(content),
            "metadata": metadata or {},
        }
        meta_path.write_text(json.dumps(meta_payload, indent=2), encoding="utf-8")
        return IPFSUploadResult(
            cid=cid,
            filename=filename,
            data_type=data_type,
            size_bytes=len(content),
            backend="local_ipfs",
            gateway_url=f"ipfs://{cid}",
        )

    def retrieve_bytes(self, cid: str) -> tuple[bytes, dict[str, Any]]:
        """Retrieve raw bytes and metadata by CID from Local store or Pinata gateway."""
        if not cid:
            raise ValueError("CID cannot be empty.")

        blob_path = self.local_store_dir / f"{cid}.bin"
        meta_path = self.local_store_dir / f"{cid}.meta.json"
        if blob_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
            return blob_path.read_bytes(), meta

        if self.pinata_jwt or not cid.startswith("QmLocal"):
            url = f"{self.pinata_gateway}/{cid}"
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            return resp.content, {"cid": cid, "backend": "pinata_gateway"}

        raise FileNotFoundError(f"IPFS CID not found in local store: {cid}")

    def upload_file(
        self,
        file_path: Path | str,
        data_type: str,
        metadata: dict[str, Any] | None = None,
    ) -> IPFSUploadResult:
        """Read a file from disk and upload it to IPFS."""
        path = Path(file_path)
        return self.upload_bytes(
            content=path.read_bytes(),
            filename=path.name,
            data_type=data_type,
            metadata=metadata,
        )
