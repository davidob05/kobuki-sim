from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'kobuki_team_b_code'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
	(os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
	(os.path.join('share', package_name, 'models'), glob(os.path.join('models', '*'))),
	(os.path.join('share', package_name, 'robots'), glob(os.path.join('robots', '*'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='aidan',
    maintainer_email='aidan@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'cam_to_img = kobuki_team_b_code.cam_to_img:main',
            'cone_classifier = kobuki_team_b_code.cone_classifier:main',
            'controller_drive = kobuki_team_b_code.controller_drive:main',
            'drive_bridge = kobuki_team_b_code.drive_bridge:main',
            'kobuki_node = kobuki_team_b_code.kobuki_node:main',
            'lane_builder = kobuki_team_b_code.lane_builder:main',
            'lap_counter = kobuki_team_b_code.lap_counter:main',
            'yolo_processing = kobuki_team_b_code.yolo_processing:main',
            'kobuki_spawner = kobuki_team_b_code.simple_spawner:main',
            'user_pipeline = kobuki_team_b_code.user_pipeline:main',
        ],
    },
)
