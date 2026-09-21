from __future__ import annotations
import hashlib,json
from pathlib import Path

CANONICAL_MODEL_ID='facebook/dino-vitb16'
CANONICAL_REVISION='f010b0593df30cda23c40c5fb62811f21e53f5ec'
PYTORCH_MODEL_SHA256='a064e36c67289caaa5c949c0b3f7f31a0fcbcba5721f5fa12419933ec1f4fe6e'

EXPECTED_CONFIG={
    'model_type':'vit',
    'hidden_size':768,
    'image_size':224,
    'intermediate_size':3072,
    'num_attention_heads':12,
    'num_channels':3,
    'num_hidden_layers':12,
    'patch_size':16,
}

def sha256_file(path:Path,chunk_size:int=8*1024*1024)->str:
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        while True:
            b=f.read(chunk_size)
            if not b:break
            h.update(b)
    return h.hexdigest()

def validate_config(config_path:Path)->dict:
    cfg=json.loads(Path(config_path).read_text(encoding='utf-8'))
    bad={k:(cfg.get(k),v) for k,v in EXPECTED_CONFIG.items() if cfg.get(k)!=v}
    if bad:raise RuntimeError(f'DINO local config mismatch: {bad}')
    arch=cfg.get('architectures')
    if arch!=['ViTModel']:raise RuntimeError(f'DINO local config architectures mismatch: {arch}')
    return cfg

def validate_local_snapshot(model_dir:str|Path)->dict:
    root=Path(model_dir).resolve()
    cfg=root/'config.json';weights=root/'pytorch_model.bin'
    if not root.is_dir():raise RuntimeError(f'DINO local model dir not found: {root}')
    if not cfg.is_file():raise RuntimeError(f'DINO local config missing: {cfg}')
    if not weights.is_file():raise RuntimeError(f'DINO local weights missing: {weights}')
    validate_config(cfg)
    digest=sha256_file(weights)
    if digest.lower()!=PYTORCH_MODEL_SHA256:
        raise RuntimeError(
            f'DINO local weights SHA256 mismatch: got {digest}, expected {PYTORCH_MODEL_SHA256}'
        )
    return {
        'model_dir':str(root),
        'model_id':CANONICAL_MODEL_ID,
        'revision':CANONICAL_REVISION,
        'pytorch_model_sha256':digest.lower(),
    }
