from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'tutor_bot'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'videos'), glob('videos/*')),
        (os.path.join('share', package_name, 'launch'), glob('launch/*')),

    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='suraj',
    maintainer_email='comuros.research@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'timer_event = tutor_bot.timer_event:main',
            'facial_expression = tutor_bot.facial_expression:main',
            'esp32_switch_publisher = tutor_bot.esp32_switch_pub:main',
            'text_to_speech = tutor_bot.text_to_speech:main',
            'event_selector = tutor_bot.event_selector:main',
            'event_selector1 = tutor_bot.event_selector1:main',
            'event_selector12 = tutor_bot.event_selector12:main',

        ],
    },
)
