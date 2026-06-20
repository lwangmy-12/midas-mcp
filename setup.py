"""Setup script for midas-mcp package."""

from setuptools import find_packages, setup

setup(
    name="midas-mcp",
    version="0.1.0",
    description="Production-quality AI assistant for MIDAS Civil NX bridge engineering",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="Bridge Engineering Team",
    author_email="engineering@example.com",
    url="https://github.com/your-org/midas-mcp",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.12",
    install_requires=[
        "mcp>=0.9.0",
        "pywin32>=306",
        "pydantic>=2.0",
        "pydantic-settings>=2.0",
        "pint>=0.23",
        "numpy>=1.26",
        "pandas>=2.1",
        "loguru>=0.7",
        "python-dotenv>=1.0",
        "pyyaml>=6.0",
        "typing-extensions>=4.8",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4",
            "pytest-cov>=4.1",
            "pytest-mock>=3.12",
            "pytest-asyncio>=0.21",
            "pytest-timeout>=2.2",
            "black>=23.12",
            "ruff>=0.1",
            "mypy>=1.7",
            "pre-commit>=3.5",
        ],
        "docs": [
            "mkdocs>=1.5",
            "mkdocs-material>=9.5",
        ],
    },
    entry_points={
        "console_scripts": [
            "midas-mcp=midas_mcp.server:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Science/Research",
        "Topic :: Scientific/Engineering",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.12",
        "Operating System :: Microsoft :: Windows",
    ],
)
