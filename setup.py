"""
Setup configuration for ECDSA Nonce Reuse Detector
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding='utf-8') if readme_file.exists() else ""

# Read requirements
requirements_file = Path(__file__).parent / "requirements.txt"
requirements = []
if requirements_file.exists():
    requirements = [
        line.strip() 
        for line in requirements_file.read_text(encoding='utf-8').splitlines()
        if line.strip() and not line.startswith('#')
    ]

setup(
    name="ecdsa-nonce-reuse-detector",
    version="1.0.0",
    author="Security Research Team",
    description="Bitcoin testnet ECDSA nonce reuse detector and private key recovery tool",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/ecdsa-nonce-reuse-detector",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "Topic :: Security :: Cryptography",
        "Topic :: Scientific/Engineering :: Mathematics",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        'dev': [
            'pytest>=7.4.0',
            'pytest-cov>=4.1.0',
            'black>=23.0.0',
            'flake8>=6.0.0',
        ]
    },
    entry_points={
        'console_scripts': [
            'nonce-detector=main:main',
        ],
    },
    include_package_data=True,
    package_data={
        '': ['config/*.yaml', 'data/test_data/*'],
    },
    keywords=[
        'bitcoin',
        'ecdsa',
        'cryptography',
        'security',
        'nonce-reuse',
        'testnet',
        'vulnerability-detection'
    ],
    project_urls={
        'Documentation': 'https://github.com/yourusername/ecdsa-nonce-reuse-detector/blob/main/README.md',
        'Source': 'https://github.com/yourusername/ecdsa-nonce-reuse-detector',
        'Tracker': 'https://github.com/yourusername/ecdsa-nonce-reuse-detector/issues',
    },
)
