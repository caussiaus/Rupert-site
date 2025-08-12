from __future__ import annotations

try:
    import torch
    print({
        'cuda_available': torch.cuda.is_available(),
        'device_count': torch.cuda.device_count(),
        'device_name': torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU',
        'cuda_version': torch.version.cuda,
        'torch_version': torch.__version__,
    })
except Exception as e:
    print({'error': str(e)})
