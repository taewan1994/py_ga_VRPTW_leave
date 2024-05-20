# -*- coding: utf-8 -*-

'''gavrptw/uitls.py'''

import os
import io
import fnmatch
from json import load, dump
from . import BASE_DIR
from loguru import logger

def make_dirs_for_file(path):
    '''gavrptw.uitls.make_dirs_for_file(path)'''
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    except OSError:
        pass


def guess_path_type(path):
    '''gavrptw.uitls.guess_path_type(path)'''
    if os.path.isfile(path):
        return 'File'
    if os.path.isdir(path):
        return 'Directory'
    if os.path.islink(path):
        return 'Symbolic Link'
    if os.path.ismount(path):
        return 'Mount Point'
    return 'Path'


def exist(path, overwrite=False, display_info=True):
    '''gavrptw.uitls.exist(path, overwrite=False, display_info=True)'''
    if os.path.exists(path):
        if overwrite:
            if display_info:
                print(f'{guess_path_type(path)}: {path} exists. Overwrite.')
            os.remove(path)
            return False
        if display_info:
            print(f'{guess_path_type(path)}: {path} exists.')
        return True
    if display_info:
        print(f'{guess_path_type(path)}: {path} does not exist.')
    return False


def load_instance(json_file):
    '''gavrptw.uitls.load_instance(json_file)'''
    if exist(path=json_file, overwrite=False, display_info=True):
        with io.open(json_file, 'rt', encoding='utf-8', newline='') as file_object:
            return load(file_object)
    return None


def merge_rules(rules):
    '''gavrptw.uitls.merge_rules(rules)'''
    is_fully_merged = True
    for round1 in rules:
        if round1[0] == round1[1]:
            rules.remove(round1)
            is_fully_merged = False
        else:
            for round2 in rules:
                if round2[0] == round1[1]:
                    rules.append((round1[0], round2[1]))
                    rules.remove(round1)
                    rules.remove(round2)
                    is_fully_merged = False
    return rules, is_fully_merged


def calculate_distance(customer1, customer2):
    '''gavrptw.uitls.calculate_distance(customer1, customer2)'''
    return ((customer1['coordinates']['x'] - customer2['coordinates']['x'])**2 + (customer1['coordinates']['y'] - customer2['coordinates']['y'])**2)**0.5


def text2json(customize=False):
    '''gavrptw.uitls.text2json(customize=False)'''
    text_data_dir = os.path.join(BASE_DIR, 'data', 'text_customize' if customize else 'text')
    json_data_dir = os.path.join(BASE_DIR, 'data', 'json_customize' if customize else 'json')
    for text_file in map(lambda text_filename: os.path.join(text_data_dir, text_filename), fnmatch.filter(os.listdir(text_data_dir), '*.txt')):
        json_data = {}
        customer_count_temp=0
        with io.open(text_file, 'rt', encoding='utf-8', newline='') as file_object:
            for line_count, line in enumerate(file_object, start=1):
                if line_count in [2, 3, 4, 6, 7, 8, 9]:
                    pass
                elif line_count == 1:
                    # <Instance name>
                    json_data['instance_name'] = line.strip()
                elif line_count == 5:
                    # <Maximum vehicle number>, <Vehicle capacity>
                    values = line.strip().split()
                    json_data['max_vehicle_number'] = int(values[0])
                    json_data['vehicle_capacity'] = float(values[1])
                elif line_count == 10:
                    # Custom number = 0, depart
                    # <Custom number>, <X coordinate>, <Y coordinate>, <Demand>, <Ready time>, <Due date>, <Service time>, <DEST>
                    values = line.strip().split()
                    json_data['depart_origin'] = {
                        'coordinates': {
                            'x': float(values[1]),
                            'y': float(values[2]),
                        },

                        'demand': float(values[3]),
                        'ready_time': float(values[4]),
                        'due_time': float(values[5]),
                        'service_time': float(values[6]),
                        'taxi_penalty': float(values[8]),
                        'bus_penalty': float(values[9])
                    }
                # elif line_count == 11:
                #     values = line.strip().split()
                #     json_data['depart_dest'] = {
                #         'coordinates': {
                #             'x': float(values[1]),
                #             'y': float(values[2]),
                #         },
                #         'demand': float(values[3]),
                #         'ready_time': float(values[4]),
                #         'due_time': float(values[5]),
                #         'service_time': float(values[6]),
                #     }
                else:
                    # <Custom number>, <X coordinate>, <Y coordinate>, <Demand>, <Ready time>, <Due date>, <Service time>
                    values = line.strip().split()
                    json_data[f'customer_{values[0]}'] = {
                        'coordinates': {
                            'x': float(values[1]),
                            'y': float(values[2]),
                        },
                        'demand': float(values[3]),
                        'ready_time': float(values[4]),
                        'due_time': float(values[5]),
                        'service_time': float(values[6]),
                        'taxi_penalty': float(values[8]),
                        'bus_penalty': float(values[9])
                    }
                    customer_count_temp += 1
        customers = ['depart_origin'] + [f'customer_{x}' for x in range(1, customer_count_temp+1)] + ['depart_dest'] # customer 1 부터 시작하는 이유: 0은 origin이니까
        json_data['distance_matrix'] = [[calculate_distance(json_data[customer1], json_data[customer2]) for customer1 in customers] for customer2 in customers]
        json_data['demand_matrix'] = None# 처리해야함 [[calculate_distance(json_data[customer1], json_data[customer2]) for customer1 in customers] for customer2 in customers]
        json_file_name = f"{json_data['instance_name']}.json"
        json_file = os.path.join(json_data_dir, json_file_name)
        print(f'Write to file: {json_file}')
        make_dirs_for_file(path=json_file)
        with io.open(json_file, 'wt', encoding='utf-8', newline='') as file_object:
            dump(json_data, file_object, sort_keys=True, indent=4, separators=(',', ': '))

def text2json_new(customize=False, json_name=''):
    '''gavrptw.uitls.text2json(customize=False)'''
    text_data_dir = os.path.join(BASE_DIR, 'data', 'text_customize' if customize else 'text')
    json_data_dir = os.path.join(BASE_DIR, 'data', 'json_customize' if customize else 'json')
    # for text_file in map(lambda text_filename: os.path.join(text_data_dir, text_filename), fnmatch.filter(os.listdir(text_data_dir), '*.txt')):
    text_file = os.path.join(text_data_dir, f"Customized_Data_{json_name}.txt")
    json_data = {}
    json_data_for_distance = {}
    customer_count_temp=0
    customer_count = set()
    with io.open(text_file, 'rt', encoding='utf-8', newline='') as file_object:
        for line_count, line in enumerate(file_object, start=1):
            if line_count <= 9:
                if line_count in [2, 3, 4, 7, 8, 9]:
                    pass
                elif line_count == 1:
                    # <Instance name>
                    json_data['instance_name'] = line.strip()
                elif line_count == 5:
                    # <Maximum vehicle number>, <Vehicle capacity>
                    values = line.strip().split()
                    json_data['max_vehicle_number'] = int(values[0])
                    json_data['vehicle_capacity'] = float(values[1])
                elif line_count == 6 :
                    try:
                        json_data['fixed_route'] = list(map(int, line.strip().split('-')))
                    except: pass

            else:
                values = line.strip().split()
                if values:
                    origin, dest, time, cluster = int(values[0]), int(values[7]), int(values[4]), int(values[10])
                    temp = {
                        'coordinates': {'x': float(values[1]), 'y': float(values[2]),},
                        'demand': int(values[3]), 'ready_time': float(values[4]),
                        'due_time': float(values[5]), 'service_time': float(values[6]),
                        'bus_penalty':float(values[9]), 'taxi_penalty': float(values[8]),
                        'destination': dest,
                    }
                    if origin==0: # 0은 origin으로 처리
                        json_data['depart_origin'] = temp
                        json_data_for_distance['depart_origin'] = temp
                    elif origin==99999: # 99999는 destination 으로 처리
                        json_data['depart_dest'] = temp
                        json_data_for_distance['depart_dest'] = temp
                    else:
                        '''
                        customers 각 Node(버스정류장)에 도착한 demand 만큼의 사람들이며,이들은 각각의 destination을 갖음.
                        customers 는 Node에 다른시간에 도착할 수 있으며(READY TIME), 이 때 Node는 origin이 될 수도 있고, 각각의 Node number가 될 수 있음. 
                        '''
                        #json_data[f'customer_{int(origin)}000{int(dest)}'] = temp
                        json_data[f'customer_{int(origin)}_{int(cluster)}_{int(dest)}'] = temp
                        json_data_for_distance[f'customer_{int(origin)}'] = temp
                        # json_data_for_distance[f'customer_{int(dest)}'] = temp
                        customer_count.add(origin)
                        if dest != 99999:
                            customer_count.add(dest)
                        else:
                            pass


    #customers = ['depart_origin'] +  [f'customer_{x}' for x in range(2, len(customer_count)+2)] + ['depart_dest'] # customer 1 부터 시작하는 이유: 0은 origin이니까
    # customer 1 있고 없고에 따라 코드 달라짐
    customers = ['depart_origin'] + [f'customer_{x}' for x in range(1, len(customer_count) + 1)] + ['depart_dest']  # customer 1 부터 시작하는 이유: 0은 origin이니까
    #json_data['distance_matrix'] = [[calculate_distance(json_data_for_distance[customer2], json_data_for_distance[customer3]) for customer2 in customers] for customer3 in customers]
    json_data['distance_matrix'] = [[calculate_distance(json_data_for_distance[customer1], json_data_for_distance[customer2]) for customer1 in customers] for customer2 in customers]
    #json_data['demand_matrix'] = None# 처리해야함 [[calculate_distance(json_data[customer1], json_data[customer2]) for customer1 in customers] for customer2 in customers]
    json_file_name = f"{json_data['instance_name']}.json"
    json_file = os.path.join(json_data_dir, json_file_name)
    print(f'Write to file: {json_file}')
    make_dirs_for_file(path=json_file)
    with io.open(json_file, 'wt', encoding='utf-8', newline='') as file_object:
        dump(json_data, file_object, sort_keys=True, indent=4, separators=(',', ': '))
