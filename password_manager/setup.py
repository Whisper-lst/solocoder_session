#!/usr/bin/env python3
"""
Setup script for the Password Manager package.
"""

from setuptools import setup, find_packages

setup(
    name="password_manager",
    version="1.0.0",
    description="A secure cross-platform password manager using C + Python",
    author="Password Manager Team",
    packages=find_packages(where="python"),
    package_dir={"": "python"},
    install_requires=[
        "cryptography>=41.0.0",
    ],
    extras_require={
        "clipboard": ["pyperclip>=1.8.0"],
    },
    entry_points={
        "console_scripts": [
            "pm=password_manager.cli:main",
            "password-manager=password_manager.cli:main",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Operating System :: Microsoft :: Windows",
        "Operating System :: POSIX :: Linux",
        "Operating System :: MacOS",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Security",
        "Topic :: Security :: Cryptography",
    ],
    keywords="password manager security encryption crypto",
)
