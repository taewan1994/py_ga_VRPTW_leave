# -*- coding: utf-8 -*-

'''gavrptw/core.py'''
#
import os
import io
import random
from csv import DictWriter
import re
from . import BASE_DIR
from .utils_hj import make_dirs_for_file, exist, load_instance, merge_rules
from .ind2route_code import ind2route, get_fixed_route_result
from .sub_route_minimum_cost import sub_route_to_minimum_cost_path
from .new_path_finder import new_path_find
import time
from tqdm import tqdm
import multiprocessing
from itertools import chain
from loguru import logger
import gc
import warnings

# 경고메세지 끄기
warnings.filterwarnings(action='ignore')

def print_route(route, merge=False):
    '''gavrptw.core.print_route(route, merge=False)'''
    route_str = 'O'
    sub_route_count = 0
    for sub_route in route:
        sub_route_count += 1
        sub_route_str = 'O'
        for customer_id in sub_route:
            sub_route_str = f'{sub_route_str} - {customer_id}'
            route_str = f'{route_str} - {customer_id}'
        sub_route_str = f'{sub_route_str} - D'
        if not merge:
            logger.info(f'  Vehicle {sub_route_count}\'s route: {sub_route_str}')
        route_str = f'{route_str} - D'
    if merge:
        logger.info(route_str)

def multi_eval_vrptw(args, individual_list, instance, unit_cost=1.0, init_cost=0, wait_cost=0, delay_cost=0, instance_list=[], costs=[]):
    output=[]
    for i in tqdm(individual_list, bar_format='{desc:<5.5}{percentage:3.0f}%|{bar:10}{r_bar}'):
        output.append(eval_vrptw(i, args, instance, unit_cost, init_cost, wait_cost, delay_cost, instance_list, costs))
    return output

    # return [eval_vrptw(i, instance, unit_cost, init_cost, wait_cost, delay_cost, instance_list, costs) for i in individual_list]
def eval_vrptw( individual, args=None, instance=None, unit_cost=1.0, init_cost=0, wait_cost=0, delay_cost=0, instance_list=[], costs=[]):
    '''gavrptw.core.eval_vrptw(individual, instance, unit_cost=1.0, init_cost=0, wait_cost=0, delay_cost=0)'''
    if isinstance(individual[0], list): return multi_eval_vrptw(args, individual, instance, unit_cost, init_cost, wait_cost, delay_cost, instance_list, costs)
    total_cost, total_distance = 0, 0
    routes = ind2route(args, individual, instance, instance_list, costs)
    max_vehicle = instance['max_vehicle_number']
    args.random_distance_onoff = False
    for sub_route in routes: # sub_route 별 최단경로 뽑고, 그것의 total_cost 계산 필요 --> 이후부분은 GA를 믿어보쟈 @_@ !!
        # sub_route = [18, 2, 14, 0, 1] # 극약처방 debug
        temp = new_path_find(args, sub_route, instance, instance_list, costs)
        sub_route_distance, sub_route_costs, on_bus_demand, mean_detour_ratio = 0, 0, 0, 0
        if temp:
            # path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs = temp
            # path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, total_wait_costs, total_detoured_costs, on_bus_demand = temp 
            
            # 원하는대로 뽑아쓸수있도록 처리
            # temp['path'], temp['total_distance'], temp['travel_time_costs'], temp['operating_costs'], temp['total_costs'], temp['total_wait_costs'], temp['total_detoured_costs'], temp['on_bus_demand'], temp['mean_detour_ratio']
            # path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, total_wait_costs, total_detoured_costs, on_bus_demand, mean_detour_ratio = temp # -> 평균우회율뽑고싶어 dictionary return처리
            sub_route_distance = temp['total_distance']
            sub_route_costs = temp['total_costs']
            on_bus_demand = temp['on_bus_demand']
            mean_detour_ratio = temp['mean_detour_ratio']
        # Update total cost
        # print(sub_route)
        total_cost = total_cost + sub_route_costs
        # print(sub_route, "문제없음")
        total_distance += sub_route_distance
        on_bus_demand += on_bus_demand
    # 차량 수에 따른 패널티 부과


    if total_cost == 0 :
       total_cost = 10000000
    if on_bus_demand < instance['vehicle_capacity']*0.8 * len(routes):
        fitness = 1.0 / total_cost * 0.00000000000001
    else: fitness = 1.0 / total_cost
    #fitness = 1.0 / total_cost
    #fitness = 1.0 / total_distance
    args.random_distance_onoff = True
    return (fitness, )



def cx_partially_matched(ind1, ind2):
    '''gavrptw.core.cx_partially_matched(ind1, ind2)'''
    cxpoint1, cxpoint2 = sorted(random.sample(range(min(len(ind1), len(ind2))), 2))
    part1 = ind2[cxpoint1:cxpoint2+1]
    part2 = ind1[cxpoint1:cxpoint2+1]
    rule1to2 = list(zip(part1, part2))
    is_fully_merged = False
    while not is_fully_merged:
        rule1to2, is_fully_merged = merge_rules(rules=rule1to2)
    rule2to1 = {rule[1]: rule[0] for rule in rule1to2}
    rule1to2 = dict(rule1to2)
    ind1 = [gene if gene not in part2 else rule2to1[gene] for gene in ind1[:cxpoint1]] + part2 + [gene if gene not in part2 else rule2to1[gene] for gene in ind1[cxpoint2+1:]]
    ind2 = [gene if gene not in part1 else rule1to2[gene] for gene in ind2[:cxpoint1]] + part1 + [gene if gene not in part1 else rule1to2[gene] for gene in ind2[cxpoint2+1:]]
    return ind1, ind2


def mut_inverse_indexes(individual):
    '''gavrptw.core.mut_inverse_indexes(individual) individual의 list 중 랜덤의 조각을 reverse해서 그 부분에 끼워넣는 코드 '''
    start, stop = sorted(random.sample(range(len(individual)), 2))
    temp = individual[start:stop+1]
    temp.reverse()
    individual[start:stop+1] = temp
    return (individual, )


def run_gavrptw(args, instance_name, unit_cost, init_cost, wait_cost, delay_cost, ind_size, pop_size, cx_pb, mut_pb, n_gen, export_csv=False, customize_data=False):
    '''gavrptw.core.run_gavrptw(instance_name, unit_cost, init_cost, wait_cost, delay_cost, ind_size, pop_size, cx_pb, mut_pb, n_gen, export_csv=False, customize_data=False)'''
    from deap import base, creator, tools
    if customize_data: json_data_dir = os.path.join(BASE_DIR, 'data', 'json_customize')
    else: json_data_dir = os.path.join(BASE_DIR, 'data', 'json')

    json_file = os.path.join(json_data_dir, f'{instance_name}.json')
    instance = load_instance(json_file=json_file)
    if instance is None: return
    costs = [unit_cost, init_cost, wait_cost, delay_cost]

    try:
        del creator.Individual
        del creator.FitnessMax
    except Exception as e:
        pass

    creator.create('FitnessMax', base.Fitness, weights=(1.0, ))
    creator.create('Individual', list, fitness=creator.FitnessMax)
    toolbox = base.Toolbox()
    # Attribute generator
    ind_list = list(filter(lambda x: 'customer' in x, [k for k in instance]))
    try: # HJ: cluster 관련 origin 처리코드 여기야여기! 진짜여기야!
        for key in ind_list:
            instance[key]['origin'] = int(key.split('_')[1])
            instance[key]['cluster'] = int(key.split('_')[2])
    except:
        for key in ind_list:
            instance[key]['origin'] = int(key.split('_')[1].split('000')[0]) # customer_10000999 이런식으로 customer 쓸 때 코드
    ind_size = len(ind_list) # customer_X 의 개수 전체
    # toolbox.register('indexes', random.sample, range(1, ind_size + 1), ind_size) # 개수 ?? 여기서 뭔가 처리하는듯함
    toolbox.register('indexes', random.sample, range(0, ind_size ), ind_size) # individuals 에 들어있는 숫자 범위 ?? 여기서 뭔가 처리하는듯함
    # Structure initializers
    toolbox.register('individual', tools.initIterate, creator.Individual, toolbox.indexes)
    toolbox.register('population', tools.initRepeat, list, toolbox.individual)
    # Operator registering
    toolbox.register('evaluate', eval_vrptw, args=args, instance=instance, unit_cost=unit_cost, init_cost=init_cost, wait_cost=wait_cost, delay_cost=delay_cost, instance_list= ind_list, costs=costs)
    toolbox.register('select', tools.selRoulette)
    toolbox.register('mate', cx_partially_matched)
    toolbox.register('mutate', mut_inverse_indexes)
    pop = toolbox.population(n=pop_size)
    # Results holders for exporting results to CSV file
    csv_data = []
    logger.info('Start of evolution')

    #fitnesses = list(map(toolbox.evaluate, pop))
    #fitnesses = list()
    # for pop_i in tqdm(pop, bar_format='{desc:<5.5}{percentage:3.0f}%|{bar:10}{r_bar}'):
    #     fitnesses.append(toolbox.evaluate(pop_i)) # pop_i: [15, 3, 20, 19, 12, 17, 21, 0, 6, 8, 24, 4, 2, 13, 22, 7, 26, 25, 1, 14, 10, 23, 9, 18, 16, 27, 5, 11]


    # Evaluate the entire population
    # HJ: For multiprocessing

    n_cpu = os.cpu_count() // 2
    while len(pop) % n_cpu != 0:
        n_cpu -=1
    if n_cpu==1: n_cpu=2
    if args.debug: n_cpu = 1

    with multiprocessing.Pool(n_cpu) as pool:
        slicing_length = len(pop)//n_cpu
        sliced_pop = [pop[slicing_length * i_cpu: slicing_length * (i_cpu + 1)] for i_cpu in range(n_cpu)]
        results = pool.map(toolbox.evaluate, sliced_pop)
        fitnesses = list(chain.from_iterable(results))
    # HJ: For multiprocessing


    generation_break_checker, best_ind_list = [], []
    for ind, fit in zip(pop, fitnesses):
        ind.fitness.values = fit
    logger.info(f'  Evaluated {len(pop)} individuals')
    # Begin the evolution
    start_time = time.time()
    for gen in range(n_gen):
        args.random_distance_onoff = True
        logger.info(f"@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
        logger.info(f"----------------------------------------------------------")
        logger.info(f"@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@")
        logger.info(f"{gen} generation Start time: {time.time() - start_time}")
        logger.info(f'-- Generation {gen} --')
        # Select the next generation individuals
        offspring = toolbox.select(pop, len(pop))
        # Clone the selected individuals
        offspring = list(map(toolbox.clone, offspring))
        # check offsprings duplicated population
        assert sum([len(set(i)) for i in offspring]) == len(offspring) * ind_size, "offspring 내부에 겹치는 customer가 존재하는것 같음"

        # Apply crossover and mutation on the offspring
        for child1, child2 in zip(offspring[::2], offspring[1::2]):
            if random.random() < cx_pb:
                toolbox.mate(child1, child2)
                del child1.fitness.values
                del child2.fitness.values
        for mutant in offspring:
            if random.random() < mut_pb:
                toolbox.mutate(mutant)
                del mutant.fitness.values
        # Evaluate the individuals with an invalid fitness
        invalid_ind = [ind for ind in offspring if not ind.fitness.valid]
        # fitnesses = map(toolbox.evaluate, invalid_ind)
        # fitnesses = list()
        # for pop_i in tqdm(invalid_ind, bar_format='{desc:<5.5}{percentage:3.0f}%|{bar:10}{r_bar}'):
        #     fitnesses.append(toolbox.evaluate(pop_i))
        with multiprocessing.Pool(n_cpu) as pool:
            slicing_length = len(pop) // n_cpu
            sliced_pop = [pop[slicing_length * i_cpu: slicing_length * (i_cpu + 1)] for i_cpu in range(n_cpu)]
            results = pool.map(toolbox.evaluate, sliced_pop)
            fitnesses = list(chain.from_iterable(results))

        for ind, fit in zip(invalid_ind, fitnesses):
            ind.fitness.values = fit
        logger.info(f'  Evaluated {len(invalid_ind)} individuals')
        # The population is entirely replaced by the offspring
        pop[:] = offspring
        # Gather all the fitnesses in one list and logger.info the stats
        fits = [ind.fitness.values[0] for ind in pop]
        length = len(pop)
        mean = sum(fits) / length
        sum2 = sum([x**2 for x in fits])
        std = abs(sum2 / length - mean**2)**0.5
        logger.info(f'  Min {min(fits)}')
        logger.info(f'  Max {max(fits)}')
        logger.info(f'  Avg {mean}')
        logger.info(f'  Std {std}')
        # Write data to holders for exporting results to CSV file

        # HJ: Generation마다 best에 대한 출력을 해보자 start
        best_ind = tools.selBest(pop, 1)[0]
        total_cost = 0
        fixed_total_cost = 0
        best_sub_paths = []
        sub_fare = 0
        args.random_distance_onoff = False # 랜덤성 제거하고 best route 뽑기
        best_route = ind2route(args, best_ind, instance, ind_list, costs)
        for idx_best, best_sub_route in enumerate(best_route):
            temp = new_path_find(args, best_sub_route, instance, ind_list, costs)
            if temp:
                # path, route_distance, route_travel_time_costs, route_operating_costs, route_costs, total_wait_costs, total_detoured_costs
                # path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, sub_route_wait_costs, sub_route_detoured_costs, on_bus_demand = temp
                path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, sub_route_wait_costs, sub_route_detoured_costs, on_bus_demand, mean_detour_ratio, not_service_costs , args.fixed_bus_passenger, args.disabled_customer=  \
                    temp['path'], temp['total_distance'], temp['travel_time_costs'], temp['operating_costs'], temp['total_costs'], temp['total_wait_costs'], temp['total_detoured_costs'], temp['on_bus_demand'], temp['mean_detour_ratio'], temp['not_service_costs'], temp['fixed_bus_passengers'], temp['disabled_customer']
                # path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, total_wait_costs, total_detoured_costs, on_bus_demand, mean_detour_ratio = temp # -> 평균우회율뽑고싶어 dictionary return처리

                total_cost = total_cost + sub_route_costs
                best_sub_paths.append(path)
                logger.info(f"Sub_Route_{idx_best}: {best_sub_route}, Cost: {sub_route_costs}")
                logger.info(f"Sub_Route_Wait_Cost: {sub_route_wait_costs}")
                logger.info(f"Sub_Route_Detoured_Cost: {sub_route_detoured_costs}")
                logger.info(f"Sub_Route_operating_cost: {operating_costs+(args.fare_list * on_bus_demand)}")
                logger.info(f"sub_route_mean_detour_ratio: {mean_detour_ratio}")
                logger.info(f"Sub_Path_{idx_best}: {' -> '.join(list(map(str, path)))}")
                logger.info(f"Sub_Route_Distance: {sub_route_distance}")
                #logger.info(f"Sub_Route_fare: {args.fare_list * sub_route_people(best_sub_route, instance, ind_list)}")
                logger.info(f"Sub_Route_fare: {args.fare_list * on_bus_demand}")
                logger.info(f"Sub_route_Loaded_people_count: {sub_route_people(best_sub_route, instance, ind_list)}")
                #logger.info(f"sub_route_pure_Operation_Cost: {total_cost - args.fare_list * sub_route_people(best_sub_route, instance, ind_list) - sub_route_detoured_costs}")
                logger.info(f"sub_route_pure_Operation_Cost: {total_cost - args.fare_list * on_bus_demand - sub_route_detoured_costs}")
                logger.info(f"not_serviced_cost: {not_service_costs}")
                logger.info(f"on_bus_demand: {on_bus_demand}")
                logger.info(f"fixed_bus_passenger_{idx_best}: {args.fixed_bus_passengers}")
                logger.info(f"disabled_customer_{idx_best}: {args.disabled_customer}")

        args.random_distance_onoff = True
        logger.info(f"Total_Cost: {total_cost}") # , if 0 mean 아직 generation이 제대로 뻗어나가지못해 나온 path가 없는듯함..

        if len(generation_break_checker)>100 and sum(generation_break_checker[-4:])//len(generation_break_checker[-4:]) * 0.98 < total_cost:
            # 적어도 10번은 무조건 진행할 수 있도록  && 마지막 3번의 평균의 95% cost보다, 현재의 cost가 크다면 (generation이 잘 진행되고있지 못하다고 판단된다면) : break
            break
        generation_break_checker.append(total_cost) ; best_ind_list.append(best_ind)
        if export_csv:
            csv_row = {
                'generation': gen,
                'evaluated_individuals': len(invalid_ind),
                'min_fitness': min(fits),
                'max_fitness': max(fits),
                'avg_fitness': mean,
                'std_fitness': std,
            }
            csv_data.append(csv_row)
    args.random_distance_onoff = False # 랜덤성 제거
    logger.info('-- End of (successful) evolution --')
    best_ind = tools.selBest(pop, 1)[0]
    # Get Best Individuals 
    logger.info('-- Get Best IndList evolution --')
    best_ind = best_ind_list[sorted([[i,v] for i,v in enumerate(generation_break_checker)], key=lambda x: x[1])[0][0]]
    logger.info(f'Best individual: {best_ind}')
    logger.info(f'Fitness: {best_ind.fitness.values[0]}')
    logger.info(f'Total cost: {1 / best_ind.fitness.values[0]}')

    total_cost = 0
    total_wait_cost = 0
    total_operating_cost = 0
    total_detour_cost = 0
    Total_distance = 0
    Total_not_service_costs = 0
    Total_fare = 0
    Total_route_loaded_people = 0
    Total_on_bus_demand = 0
    Total_fixed_bus_passengers = 0

    fixed_total_cost=0
    best_route = ind2route(args, best_ind, instance, ind_list, costs)
    best_sub_paths = []
    best_fixed_paths=[]
    logger.info(f'HJ Changed output logger.info\n')
    for idx_best, best_sub_route in enumerate(best_route):
        logger.info(f"\n")
        # final_route, sub_route_distance, sub_route_time_cost, sub_route_transport_cost = sub_route_to_minimum_cost_path(best_sub_route, instance, ind_list, costs=costs)
        temp = new_path_find(args, best_sub_route, instance, ind_list, costs)
        # path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, sub_route_wait_costs, sub_route_detoured_costs, on_bus_demand = temp
        path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, sub_route_wait_costs, sub_route_detoured_costs, on_bus_demand, mean_detour_ratio, not_service_costs , args.fixed_bus_passenger, args.disabled_customer=  \
                    temp['path'], temp['total_distance'], temp['travel_time_costs'], temp['operating_costs'], temp['total_costs'], temp['total_wait_costs'], temp['total_detoured_costs'], temp['on_bus_demand'], temp['mean_detour_ratio'], temp['not_service_costs'], temp['fixed_bus_passengers'], temp['disabled_customer']
        # Obtain sub-route cost
        # sub_route_cost = sub_route_time_cost + sub_route_transport_cost + len(best_route) * 10
        # Update total cost

        total_cost = total_cost + sub_route_costs
        total_wait_cost = total_wait_cost + sub_route_wait_costs
        total_detour_cost = total_detour_cost + sub_route_detoured_costs
        total_operating_cost = total_operating_cost + operating_costs
        # Total_Demand = Total_Demand + sub_route_people(best_sub_route, instance, ind_list)
        Total_distance = Total_distance + sub_route_distance
        Total_not_service_costs = Total_not_service_costs + not_service_costs
        Total_on_bus_demand += on_bus_demand
        Total_fare = Total_fare + args.fare_list * on_bus_demand



        best_sub_paths.append(path)
        disabled_customer_set = []
        for i in ind_list:
            if i not in best_sub_route:
                disabled_customer_set.append(i)
        sub_route_loaded_people = sub_route_people(best_sub_route, instance, ind_list)
        Total_route_loaded_people += sub_route_loaded_people

        logger.info(f"Sub_Route_{idx_best}: {best_sub_route}, Cost: {sub_route_costs}")
        logger.info(f"Sub_Path_{idx_best}: {  ' -> '.join(list(map(str, path))) }")
        logger.info(f"Sub_Route_Wait_Cost: {sub_route_wait_costs}")
        logger.info(f"Sub_Route_Detoured_Cost: {sub_route_detoured_costs}")
        logger.info(f"Sub_Route_Distance: {sub_route_distance}")
        logger.info(f"sub_route_Operation_Cost: {operating_costs+(args.fare_list * on_bus_demand)}")
        logger.info(f"sub_route_mean_detour_ratio: {mean_detour_ratio}")
        logger.info(f"sub_route_pure_Operation_Cost: {total_cost + args.fare_list * on_bus_demand -sub_route_detoured_costs}")
        logger.info(f"sub_route_Loaded_people_count: {sub_route_loaded_people}")
        logger.info(f"Sub_Route_fare: { args.fare_list * on_bus_demand}")
        logger.info(f"Total_not_serviced_cost: {not_service_costs}")
        logger.info(f"On_bus_demand: {on_bus_demand}")
        logger.info(f"ind_list: {ind_list}\n")
        logger.info(f"fixed_bus_passenger_{idx_best}: {args.fixed_bus_passengers}")
        logger.info(f"disabled_customer_{idx_best}: {args.disabled_customer}")

    logger.info(f"\n")
    logger.info(f"Route_Total_Cost: {total_cost}")
    logger.info(f"Route_Total_wait Cost: {total_wait_cost}")
    logger.info(f"Route_Total_detour Cost: {total_detour_cost}")
    logger.info(f"Route_Total_operating Cost: {total_operating_cost + Total_fare}")
    logger.info(f"Route_Total_Demand: {Total_route_loaded_people}")
    logger.info(f"Route_Total_Distance: {Total_distance}")
    logger.info(f"not_serviced_cost: {Total_not_service_costs}")
    logger.info(f"Total_fare: {Total_fare}")
    logger.info(f"Total_passenger: {Total_on_bus_demand}")
    logger.info(f"Total_OD: {total_demand(instance, ind_list)}")

    #logger.info(f"Sub_Route_fare: {total_cost - 1450 * sub_route_people(best_sub_route, instance, ind_list)}")


    # if export_csv:
    #     csv_file_name = f'{instance_name}_uC{unit_cost}_iC{init_cost}_wC{wait_cost}_dC{delay_cost}_iS{ind_size}_pS{pop_size}_cP{cx_pb}_mP{mut_pb}_nG{n_gen}.csv'
    #     csv_file = os.path.join(args.log_dir, csv_file_name)
    #     logger.info(f'Write to file: {csv_file}')
    #     make_dirs_for_file(path=csv_file)
    #     if not exist(path=csv_file, overwrite=True):
    #         with io.open(csv_file, 'wt', encoding='utf-8', newline='') as file_object:
    #             fieldnames = [
    #                 'generation',
    #                 'evaluated_individuals',
    #                 'min_fitness',
    #                 'max_fitness',
    #                 'avg_fitness',
    #                 'std_fitness',
    #             ]
    #             writer = DictWriter(file_object, fieldnames=fieldnames, dialect='excel')
    #             writer.writeheader()
    #             for csv_row in csv_data:
    #                 writer.writerow(csv_row)

    logger.info(f"@@@@@@@@@@@@@@@@@@CSV_OUTPUT__Version_1_@@@@@@@@@@@@@@@@@@\n\n")
    for csv_row in csv_data:
        logger.info(csv_row)
    logger.info(f"@@@@@@@@@@@@@@@@@@CSV_OUTPUT__Version_2_@@@@@@@@@@@@@@@@@@\n\n")
    logger.info("generation, evaluated_individuals, min_fitness, max_fitness, avg_fitness, std_fitness")
    for csv_row in csv_data:
        logger.info(f'{", ".join([str(i[1]) for i in csv_row.items()])}')

    gc.collect()

def sub_route_people(best_sub_route, instance, ind_list):
    total_loaded_count=0
    for idx, route in enumerate(best_sub_route):
        tempcustomer = instance[ind_list[route]]
        total_loaded_count += tempcustomer['demand']
    return total_loaded_count

def total_demand(instance, ind_list):
    total_demand=0
    for idx in ind_list:
        total_demand += instance[idx]['demand']
    return total_demand