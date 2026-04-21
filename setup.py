#!/usr/bin/env python3
"""
Setup script for dln2-gpio-wrapper package.
"""

import os

from setuptools import find_packages, setup


def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), "README.md")
    if os.path.exists(readme_path):
        with open(readme_path, "r", encoding="utf-8") as file_obj:
            return file_obj.read()
    return "DLN2 GPIO Wrapper - A Python library for interfacing with DLN2 GPIO adapters"


def read_version():
    version_file = os.path.join(
        os.path.dirname(__file__), "dln2_gpio_wrapper", "__init__.py"
    )
    if os.path.exists(version_file):
        with open(version_file, "r", encoding="utf-8") as file_obj:
            for line in file_obj:
                if line.startswith("__version__"):
                    return line.split("=")[1].strip().strip('"').strip("'")
    return "0.1.0"


setup(
    name="dln2-gpio-wrapper",
    version=read_version(),
    author="IPM Group",
    author_email="",
    description="A Python library for interfacing with DLN2 GPIO adapters",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/syabyr/dln2_gpio_wrapper",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: System :: Hardware :: Hardware Drivers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: POSIX :: Linux",
        "Operating System :: Microsoft :: Windows",
        "Operating System :: MacOS",
    ],
    python_requires=">=3.7",
    install_requires=[
        "pyusb>=1.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov",
            "black",
            "flake8",
            "mypy",
        ],
    },
    entry_points={
        "console_scripts": [
            "dln2-gpio-info=dln2_gpio_wrapper.examples.gpio_info:main",
            "dln2-gpio-watch=dln2_gpio_wrapper.examples.gpio_watch:main",
            "dln2-gpio-toggle=dln2_gpio_wrapper.examples.gpio_toggle:main",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/syabyr/dln2_gpio_wrapper/issues",
        "Source": "https://github.com/syabyr/dln2_gpio_wrapper",
        "Documentation": "https://github.com/syabyr/dln2_gpio_wrapper#readme",
    },
    keywords="dln2 gpio usb hardware driver",
    include_package_data=True,
    zip_safe=False,
)
