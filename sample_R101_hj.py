# -*- coding: utf-8 -*-

'''sample_R101.py'''

import random
from gavrptw.core_hj import run_gavrptw
from gavrptw.core_hj_fixed_path import run_vrptw_fixed

def main():
    '''main()'''
    random.seed(64)

    instance_name = 'Customized_Data_tw2_sample_7x7_ready=0'
    #instance_name = 'Customized_Data_tw2_sample_7x7_route_2_fixed'
    #instance_name = 'Customized_Data_tw2_sample_7x7'
    #instance_name = 'Customized_Data_tw2_sample_7x7_route_1_fixed'

    # instance_name = 'Customized_Data_hj_fixed_1'

    """
    origin : 0 
    destination: 99999
    customers: 1~89999
    여기서 사용될 Customized_Data 에서는 customer(node)의 수를 1~89999 까지의 개수 (max 90000개) 까지의 노드 수만 계산하고자 만들어진 코드임 
    """

    #unit_cost = 8.0 # 단위 거리 당 비용
    #init_cost = 60.0 # 차량 한 대 당 기본 운행 비용
    #wait_cost = 1.5 # 내가 기다리는데 늦게와서 cost # service 받는 시점에 발생
    #delay_cost = 1 # 내가 늦게 목적지로 도착하게되서 발생하는 cost # 목적지 도착 시 발생

    unit_cost = 428
    init_cost = 58291
    wait_cost = 695.4
    delay_cost = 537.5

   # ind_size = 25
    ind_size = 15
    pop_size = 100
    cx_pb = 0.85
    mut_pb = 0.01
    n_gen = 50

    export_csv = False # csv로 저장하고싶으면 여기에 True 입력하기
    if 'fixed' in instance_name.lower():
        run_vrptw_fixed(instance_name=instance_name, unit_cost=unit_cost, init_cost=init_cost, \
            wait_cost=wait_cost, delay_cost=delay_cost, ind_size=ind_size, pop_size=pop_size, \
            cx_pb=cx_pb, mut_pb=mut_pb, n_gen=n_gen, export_csv=export_csv, customize_data=True if 'custom' in instance_name.lower() else False)
    else:
        run_gavrptw(instance_name=instance_name, unit_cost=unit_cost, init_cost=init_cost, \
        wait_cost=wait_cost, delay_cost=delay_cost, ind_size=ind_size, pop_size=pop_size, \
        cx_pb=cx_pb, mut_pb=mut_pb, n_gen=n_gen, export_csv=export_csv, customize_data=True if 'custom' in instance_name.lower() else False)

def get_Fixed_route_cost(instance_name, costs): # 나중을 위한 코드
    import os
    from gavrptw import BASE_DIR
    from gavrptw.utils_hj import load_instance

    json_data_dir = os.path.join(BASE_DIR, 'data', 'json_customize')
    json_file = os.path.join(json_data_dir, f'{instance_name}.json')
    instance = load_instance(json_file=json_file)
    if instance is None: return
    # costs = [unit_cost, init_cost, wait_cost, delay_cost]
    # Attribute generator
    ind_list = list(filter(lambda x: 'customer' in x, [k for k in instance]))

    for key in ind_list:
        instance[key]['origin'] = int(key.split('_')[1].split('000')[0])
    ind_size = len(ind_list) # customer_X 의 개수 전체


if __name__ == '__main__':
    main()
