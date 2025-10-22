from setuptools import find_packages, setup
from glob import glob
import os

package_name = 'lerobot_arm'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),

        (os.path.join('share', package_name, 'llm_argument'), glob('llm_argument/*')),
        (os.path.join('share', package_name, 'config'), glob('config/*')),
        (os.path.join('share', package_name, 'launch'), glob('launch/*')),

    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='suraj',
    maintainer_email='surajb@iitgn.ac.in',
    description='TODO: Package description',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'lerobot1_llm = lerobot_arm.lerobot1_llm:main',
            'lerobot2_llm = lerobot_arm.lerobot2_llm:main',
            'lerobot_state_pub =lerobot_arm.lerobot_state_pub:main',


        ],
    },
)
