# -*- coding: utf-8 -*-

'''sample_R101.py'''

import random
from gavrptw.core_hj import run_gavrptw


def main():
    '''main()'''
    random.seed(64)

    # instance_name = 'Customized_Data_hj2'
    instance_name = 'Customized_Data_tw2'
    """
    origin : 0~100 
    destination: 900~999
    customers: 100~899
    여기서 사용될 Customized_Data 에서는 customer(node)의 수를 100~899 까지의 개수 (max 800개) 까지의 노드 수만 계산하고자 만들어진 코드임 
    """

    unit_cost = 8.0
    init_cost = 60.0
    wait_cost = 0.5
    delay_cost = 1.5

   # ind_size = 25
    ind_size = 100
    pop_size = 100
    cx_pb = 0.85
    mut_pb = 0.01
    n_gen = 100

    export_csv = True

    run_gavrptw(instance_name=instance_name, unit_cost=unit_cost, init_cost=init_cost, \
        wait_cost=wait_cost, delay_cost=delay_cost, ind_size=ind_size, pop_size=pop_size, \
        cx_pb=cx_pb, mut_pb=mut_pb, n_gen=n_gen, export_csv=export_csv, customize_data=True if 'custom' in instance_name.lower() else False)


if __name__ == '__main__':
    main()
