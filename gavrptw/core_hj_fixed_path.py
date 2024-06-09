# -*- coding: utf-8 -*-

import os
import io
import random
from csv import DictWriter
# from deap import base, creator, tools
from . import BASE_DIR
from .utils_hj import make_dirs_for_file, exist, load_instance, merge_rules
from .ind2route_code import ind2route, get_fixed_route_result
from .sub_route_minimum_cost import sub_route_to_minimum_cost_path
from collections import defaultdict
from .new_path_finder import fixed_path_traveler
import time
from tqdm import tqdm
import multiprocessing
from itertools import chain
from loguru import logger
import gc
import warnings


def run_vrptw_fixed(args, instance_name, unit_cost, init_cost, wait_cost, delay_cost, ind_size, pop_size, cx_pb, mut_pb, n_gen, export_csv=False, customize_data=False):
    '''gavrptw.core.run_gavrptw(instance_name, unit_cost, init_cost, wait_cost, delay_cost, ind_size, pop_size, cx_pb, mut_pb, n_gen, export_csv=False, customize_data=False)'''
    if customize_data: json_data_dir = os.path.join(BASE_DIR, 'data', 'json_customize')
    else: json_data_dir = os.path.join(BASE_DIR, 'data', 'json')

    json_file = os.path.join(json_data_dir, f'{instance_name}.json')
    instance = load_instance(json_file=json_file)
    if instance is None: return
    dist_matrix = instance['distance_matrix']
    costs = [unit_cost, init_cost, wait_cost, delay_cost]

    try:
        del creator.Individuals
        del creator.FitnessMax
    except Exception as e:
        pass

    creator.create('FitnessMax', base.Fitness, weights=(1.0,))
    creator.create('Individual', list, fitness=creator.Fitnessmax)
    toolbox = base.Toolbox()


    instance_list = list(filter(lambda x: 'customer' in x, [k for k in instance]))
    for key in instance_list:
        instance[key]['origin'] = int(key.split('_')[1])
        instance[key]['cluster'] = int(key.split('_')[2])


    logger.info("Instance 처리완료")
    node_origins, node_destinations = set(), set()
    node_origin_dict = defaultdict(list)
    node_origins.add(0)  # 0번에서 출발하는 코스 default 추가
    # node_destinations.add(-1) # 무조건 마지막 종착지는 -1이어야하므로

    node_distances = defaultdict(dict)
    node_off_dic = defaultdict(int) # 각 node별 하차할 인원이 기록된 dict
    for idx, instance_idx in enumerate(instance_list):  # 먼저 sub_route 에 존재하는 customer에 대한 origin, destination 처리
        inst = instance[instance_idx]  # "customer_10003={,,,}", "customer_20004" ,,, 들이 나올예정
        #ori, dest = list(map(int, instance_idx.split('_')[-1].split('000')))
        node_origins.add(ori)
        node_destinations.add(dest if dest != 99999 else -1)
        node_origin_dict[ori].append(inst)
    all_nodes = node_origins.union(node_destinations)

    # make 각 node에서 모든 node 까지의 distance 미리 만들어놓기 (계산효율성)
    for ori_all_nodes in all_nodes:
        node_distances[ori_all_nodes] = {destination: dist_matrix[ori_all_nodes][destination] for destination in all_nodes}  # list(filter(lambda x: x != ori, all_nodes))

    #fixed path 돌리기 위한 부분
    total_costs, total_distances, operating_costs, travel_time_costs = 0, 0, 0, 0
    raw_fixed_path = instance['fixed_route']
    fixed_path_list = []
    temp_fixed_path = []
    if instance['fixed_route'][-1] != -1 : instance['fixed_route'].append(-1)
    for idxx, fixed_node in enumerate(raw_fixed_path):
        temp_fixed_path.append(fixed_node)
        traveler_input = temp_fixed_path[:] if temp_fixed_path[-1]==-1 else temp_fixed_path + [-1]
        traveler_output = fixed_path_traveler(traveler_input, node_origin_dict, node_distances, costs, instance)
        if traveler_output :
            path, route_distance, route_travel_time_costs, route_operating_costs, route_costs, total_wait_costs, total_detoured_costs = traveler_output
            total_distances += route_distance
            travel_time_costs += route_travel_time_costs
            operating_costs = route_operating_costs
            total_costs = travel_time_costs + operating_costs
            # logger.info(f"\nNode: {raw_fixed_path[:idxx]} 까지 진행 , Cost: {route_costs}")
            logger.info(f"Sub_Route_: {traveler_input} 까지 진행 , Cost: {route_costs:.3f}")
            logger.info(f"Sub_Path_: {' -> '.join(list(map(str, path)))}")
            logger.info(f"Wait_Cost: {total_wait_costs:.3f}")
            logger.info(f"Detoured_Cost: {total_detoured_costs:.3f}")
            logger.info(f"Total_Distance: {total_distances:.3f}")
            logger.info(f"Total_Operation cost: {operating_costs:.3f}")
            logger.info(f"Total_Cost: {total_costs:.3f}\n")

        else:
            fixed_path_list.append(temp_fixed_path)
            temp_fixed_path = [fixed_node, ]
            logger.info(f"new fixed_path_list: {fixed_path_list}\n, temp_fixed_path: {temp_fixed_path}")
        # 일단 아직은 좀더 처리 필요한 코드 상태


    # total_cost = sum(time_costs) + fixed_transport_cost
    # 평균재차인원 =  sum(재차인원list) / (len(재차인원list)-1)
    # logger.info(f"FIXED_평균재차인원: {평균재차인원:.3f} 명/정거장")
    # logger.info(f"FIXED_Transport_Cost: {fixed_transport_cost:.3f}")
    # logger.info(f"FIXED_Total_Cost: {total_cost:.3f}")


