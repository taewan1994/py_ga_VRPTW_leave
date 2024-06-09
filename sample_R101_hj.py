# -*- coding: utf-8 -*-

'''sample_R101.py'''
import os 
import sys 
import argparse
import random
from gavrptw.core_hj import run_gavrptw
from gavrptw.core_hj_fixed_path import run_vrptw_fixed
from loguru import logger
from datetime import datetime, timezone
from pytz import timezone
import gc 
import warnings

# 경고메세지 끄기
warnings.filterwarnings(action='ignore')

def get_args():
    parser = argparse.ArgumentParser()
    
    parser.add_argument('--home', type=str, default=os.path.dirname(__file__))
    parser.add_argument('--time', type=str, default=datetime.now(timezone('Asia/Seoul')).strftime('%y%m%d_%H%M%S'))
    parser.add_argument('--log_dir', type=str, default='logs')
    parser.add_argument("--debug", action='store_true', help="Whether to run debug.")  
    
    parser.add_argument('--mode', type=str, default='dynamic', choices=['dynamic','fixed'])
    parser.add_argument('--log_name', type=str, default='veh1, cap50, detour0.4-0.6')
    parser.add_argument('--instance_name', type=str, default='Customized_Data_7x7_OD_50,1to9')
    #25인승 = 1037, 40인승 = 1699
    parser.add_argument('--unit_cost', type=float, default=80.58)
    # 25인승 = 24353/1일, 40인승 = 60883/1일 (현대자동차): 초기가액(8천만, 2억) / 9년 / 365
    # 20인승 기준 고정비: 523,620 /1일, 변동비: 48.25 / 1분 # 40인승(1.67배) 고정비:  874,445 / 1일, 변동비: 80.58, 시내버스: 684,670 / 127.4
    parser.add_argument('--init_cost', type=float, default=874445)
    parser.add_argument('--wait_cost', type=float, default=819.8)
    parser.add_argument('--delay_cost', type=float, default=447.5)
    # IVTT = 447.5 , 1.832 / 1.416
    parser.add_argument('--final_destination_list', type=list, default=[-1,])
    parser.add_argument('--first_list', type=list, default=[0,])

    # Random 
    # random_distance_ratio, random_slow_ratio, random_slow_distance_ratio_1, random_slow_distance_ratio_2
    parser.add_argument('--random_distance_onoff', type=bool, default=True)  # 랜덤성 부여 - 제거
    parser.add_argument('--random_distance_ratio', type=float, default=0.1) # 10%의 확률로 저감할지 결정
    parser.add_argument('--random_slow_ratio', type=float, default=0.1) # 10%확률로 저감시 얼마나 저감할지 결정
    parser.add_argument('--random_slow_distance_ratio_1', type=float, default=0.1) # 90%확률로 저감시 속도의 10%만큼 저하
    parser.add_argument('--random_slow_distance_ratio_2', type=float, default=0.2) # 10%확률로 저감시 속도의 20%만큼 저하
    
    parser.add_argument('--vehicle_avg_speed', type=int, default=20 , help="차량들의 평균적인 속도 (km/h) ")

    parser.add_argument('--detour_rate_threshold', type=float, default=100)
    parser.add_argument('--fare_list', type=float, default=1450)

    parser.add_argument('--ind_size', type=int, default=15)
    parser.add_argument('--pop_size', type=int, default=50)
    parser.add_argument('--cx_pb', type=float, default=0.9)
    parser.add_argument('--mut_pb', type=float, default=0.03)
    parser.add_argument('--n_gen', type=int, default=2)

    parser.add_argument('--export_csv', type=bool, default=True)

    args = parser.parse_args()
    return args

def args_setting(args):

    args.log_dir = os.path.join(args.home, args.log_dir, f"{args.time}_{args.mode[0].upper()}_{args.instance_name}_{args.detour_rate_threshold}")
    makedirs(os.path.join(args.home, args.log_dir))
    makedirs(args.log_dir)

    if args.debug : args.n_gen, args.pop_size = 2, 50
    return args

def makedirs(path):
    if not os.path.exists(path):
        os.makedirs(path)

def initLogging(args):
    import git ## pip install gitpython
    filename = f"{args.time}_{args.log_name}.txt" 
    if args.debug: filename = f"DEBUG_{filename}"
    if os.path.exists(os.path.join(args.log_dir, filename)): 
        logger.info("log_dir exists. ")
    filename = os.path.join(args.log_dir, filename)
    logger.remove()
    fmt = "<green>{time:YYMMDD_HH:mm:ss}</green> | {message}"
    # if not args.debug : 
    logger.add(filename, format=fmt, encoding='utf-8')
    logger.add(sys.stdout, format=fmt, level="INFO", colorize=True)
    logger.info(f"FILENAME: {filename}")
    try: logger.info(f"Git commit massages: {git.Repo(search_parent_directories=True).head.object.hexsha[:7]}")
    except: pass
    logger.info('Commend: {}'.format(', '.join(map(str, sys.argv))))
    logger.info(f'@@@@@@@@@@Args:@@@@@@@')
    for k,v in vars(args).items():
        logger.info(f"{k}: {v}")
    
    return logger

def main(args = None):
    '''main()'''
    if args: pass 
    else: args = get_args()
    args = args_setting(args)
    logger = initLogging(args)
    random.seed(64)

    # instance_name = 'Customized_Data_7x7_OD_50,1to9'
    #instance_name = 'Customized_Data_tw2_sample_7x7_route_2_fixed'
    #instance_name = 'Customized_Data_tw2_sample_7x7'
    #instance_name = 'Customized_Data_tw2_sample_7x7_route_1_fixed'

    # instance_name = 'Customized_Data_hj_fixed_1'
    instance_name = args.instance_name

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

    unit_cost = args.unit_cost 
    init_cost = args.init_cost 
    wait_cost = args.wait_cost 
    delay_cost = args.delay_cost 

    ind_size = args.ind_size 
    pop_size = args.pop_size 
    cx_pb = args.cx_pb 
    mut_pb = args.mut_pb 
    n_gen = args.n_gen 
   # ind_size = 25


    export_csv = args.export_csv # csv로 저장하고싶으면 여기에 True 입력하기

    #if 'fixed' in instance_name.lower():
    #    run_vrptw_fixed(args=args, instance_name=instance_name,unit_cost=unit_cost, init_cost=init_cost, \
    #        wait_cost=wait_cost, delay_cost=delay_cost, ind_size=ind_size, pop_size=pop_size, \
    #        cx_pb=cx_pb, mut_pb=mut_pb, n_gen=n_gen, export_csv=export_csv, customize_data=True if 'custom' in instance_name.lower() else False)
    #else:
    #    run_gavrptw(args=args, instance_name=instance_name, unit_cost=unit_cost, init_cost=init_cost, \
    #    wait_cost=wait_cost, delay_cost=delay_cost, ind_size=ind_size, pop_size=pop_size, \
    #    cx_pb=cx_pb, mut_pb=mut_pb, n_gen=n_gen, export_csv=export_csv, customize_data=True if 'custom' in instance_name.lower() else False)

    run_gavrptw(args=args, instance_name=instance_name, unit_cost=unit_cost, init_cost=init_cost, \
                wait_cost=wait_cost, delay_cost=delay_cost, ind_size=ind_size, pop_size=pop_size, \
                cx_pb=cx_pb, mut_pb=mut_pb, n_gen=n_gen, export_csv=export_csv, customize_data=True if 'custom' in instance_name.lower() else False)
    gc.collect()


# def get_Fixed_route_cost(instance_name, costs): # 나중을 위한 코드
#     import os
#     from gavrptw import BASE_DIR
#     from gavrptw.utils_hj import load_instance
#
#     json_data_dir = os.path.join(BASE_DIR, 'data', 'json_customize')
#     json_file = os.path.join(json_data_dir, f'{instance_name}.json')
#     instance = load_instance(json_file=json_file)
#     if instance is None: return
#     # costs = [unit_cost, init_cost, wait_cost, delay_cost]
#     # Attribute generator
#     ind_list = list(filter(lambda x: 'customer' in x, [k for k in instance]))
#
#     for key in ind_list:
#         instance[key]['origin'] = int(key.split('_')[1].split('000')[0])
#     ind_size = len(ind_list) # customer_X 의 개수 전체

def main_starter():
    # instance_name=['Customized_Data_7x7_OD_50,1to9', 'Customized_Data_tw2_sample_7x7_route_2_fixed']
    detour_rate_threshold_list=[1.2, 1.4, 1.6, 1.8, 100] # [0.2, 0.4, 0.6, 0.8]
    fare_list = [1000, 2000, 3000, 4000]
    #detour_rate_threshold_list = [1.0]



##
##
    ###
    #args = get_args()
    #args.instance_name = 'Customized_Data_cap40,0700-0730_to_mangpo_allstop_sc3,Detour_x'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12,11,7]
    #args.first_list = [0, 1, 2,3]
    #main(args)
    #gc.collect()

    args = get_args()
    args.instance_name = 'Customized_Data_cap40,0730-0800_to_mangpo_allstop_sc3,Detour_x'
    args.detour_rate_threshold = 1.2
    args.final_destination_list = [-1, 12,11,7]
    args.first_list = [0, 1,2,3 ]
    main(args)
    gc.collect()

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0700-0730_to_byungjum_allstop_sc3,Detour_x'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, 6]
    #main(args)
    #gc.collect()


    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0730-0800_to_byungjum_allstop_sc3,Detour_x'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, 6]
    #main(args)
    #gc.collect()

    ##

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0700-0730_to_byungjum_allstop,1-2-12,Detour_x_fixed'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, ]
    #main(args)
    #gc.collect()

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0700-0730_to_byungjum_allstop,1-6-12,Detour_x_fixed'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, 6]
    #main(args)
    #gc.collect()

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0730-0800_to_byungjum_allstop,1-2-12,Detour_x_fixed'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, ]
    #main(args)
    #gc.collect()

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0730-0800_to_byungjum_allstop,1-6-12,Detour_x_fixed'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, 6]
    #main(args)
    #gc.collect()

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0700-0730_to_mangpo_allstop,1-2-12,Detour_x_fixed'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, 6]
    #main(args)
    #gc.collect()

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0700-0730_to_mangpo_allstop,1-3-12,Detour_x_fixed'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, ]
    #main(args)
    #gc.collect()

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0730-0800_to_mangpo_allstop,1-2-12,Detour_x_fixed'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, 6]
    #main(args)
    #gc.collect()

    #args = get_args()  # Customized_Data_cap20,to_line1,07-0730,Detour_x.json
    #args.instance_name = 'Customized_Data_cap40,0730-0800_to_mangpo_allstop,1-3-12,Detour_x_fixed'
    #args.detour_rate_threshold = 1.2
    #args.final_destination_list = [-1, 12, 10, 11]
    #args.first_list = [0, 1, 2, ]
    #main(args)
    #gc.collect()

    #for fare_list in fare_list:
    #    args = get_args()
    #    args.instance_name = 'Customized_Data_cap40,OD50,Detour_x'
    #    args.detour_rate_threshold = 1.4
    #    args.final_destination_list = [-1, 9, 10]
    #    args.fare_list = fare_list
    #    args.first_list = [0,1, 2, 3]
    #    main(args)
    #    gc.collect()

    #for fare_list in fare_list:
    #    args = get_args()
    #    args.instance_name = 'Customized_Data_cap20,OD50,Detour_x'
    #    args.detour_rate_threshold = 1.2
    #    args.final_destination_list = [-1, 9, 10]
    #    args.fare_list = fare_list
    #    args.first_list = [0,1, 2, 3]
    #    main(args)
    #    gc.collect()

    #for detour_rate in detour_rate_threshold_list:
    #    args = get_args()
    #    args.instance_name = 'Customized_Data_cap20,0700-0730_to_byungjum,Detour_x'
    #    args.detour_rate_threshold = detour_rate
    #    args.final_destination_list = [-1, 12]
    #    args.first_list = [0,1, ]
    #    main(args)
    #    gc.collect()
#
    #for detour_rate in detour_rate_threshold_list:
    #    args = get_args()
    #    args.instance_name = 'Customized_Data_cap20,0730-0800_to_byungjum,Detour_x'
    #    args.detour_rate_threshold = detour_rate
    #    args.final_destination_list = [-1, 12]
    #    args.first_list = [0, 1, ]
    #    main(args)
    #    gc.collect()
#
    #for detour_rate in detour_rate_threshold_list:
    #    args = get_args()
    #    args.instance_name = 'Customized_Data_cap20,0700-0730_to_mangpo,Detour_x'
    #    args.detour_rate_threshold = detour_rate
    #    args.final_destination_list = [-1, 12]
    #    args.first_list = [0, 1, ]
    #    main(args)
    #    gc.collect()
#
    #for detour_rate in detour_rate_threshold_list:
    #    args = get_args()
    #    args.instance_name = 'Customized_Data_cap20,0730-0800_to_mangpo,Detour_x'
    #    args.detour_rate_threshold = detour_rate
    #    args.final_destination_list = [-1, 12]
    #    args.first_list = [0, 1, ]
    #    main(args)
    #    gc.collect()

    ### Start 1st program

    #args = get_args()
    #args.instance_name = 'Customized_Data_cap20,OD25,Detour_x'
    ## args.detour_rate_threshold = detour_rate
    #args.final_destination_list = [-1, 9, 10]
    #args.first_list = [0, 1, 2, 3]
    #main(args)

    ### For문 예시
    # for detour_rate in detour_rate_threshold_list:
    #     args=get_args()
    #     args.instance_name = 'Customized_Data_tw2_sampaaasdasds'
    #     args.detour_rate_threshold = detour_rate
    #     main(args)
    ### 이런식으로 args 새로 받아온 다음, instance_name, detour_rate_threshold 들 지정해주고, 돌려도 됨.






if __name__ == '__main__':
    main_starter()
