from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'kobuki_matthew_test_code'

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
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Matthew',
    maintainer_email='matthewjamesmacphaildev@gmail.com',
    description='Trying to see if I can create a whole kobuki node',
    license='UGRACING DRIVERLESS PRIVATE LICENSE',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'controller = kobuki_matthew_test_code.controller:main',
            'path_planning = kobuki_matthew_test_code.path_planning:main',
            'yolo_cam = kobuki_matthew_test_code.yolo_cam:main'
            
        ],
    },
)
