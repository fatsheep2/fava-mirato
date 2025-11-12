from setuptools import setup, find_packages

setup(
    name="fava-mirato",
    version="0.1.0",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "fava>=1.24",
        "beancount>=2.3",
        "requests>=2.31.0",
        "pyyaml>=6.0",
        "aiohttp>=3.9.0",
    ],
    extras_require={
        "ollama": ["ollama>=0.1.0"],
    },
)

