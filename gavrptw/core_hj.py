# -*- coding: utf-8 -*-

'''gavrptw/core.py'''
#
import os
import io
import random
from csv import DictWriter

from . import BASE_DIR
from .utils_hj import make_dirs_for_file, exist, load_instance, merge_rules
from .ind2route_code import ind2route, get_fixed_route_result
from .sub_route_minimum_cost import sub_route_to_minimum_cost_path
from .new_path_finder import new_path_find
import time
from tqdm import tqdm
import multiprocessing
from itertools import chain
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
            print(f'  Vehicle {sub_route_count}\'s route: {sub_route_str}')
        route_str = f'{route_str} - D'
    if merge:
        print(route_str)


def eval_vrptw(individual, instance, unit_cost=1.0, init_cost=0, wait_cost=0, delay_cost=0, instance_list=[], costs=[]):
    '''gavrptw.core.eval_vrptw(individual, instance, unit_cost=1.0, init_cost=0, wait_cost=0, delay_cost=0)'''
    total_cost, total_distance = 0, 0
    routes = ind2route(individual, instance, instance_list, costs)
    max_vehicle = instance['max_vehicle_number']
    for sub_route in routes: # sub_route 별 최단경로 뽑고, 그것의 total_cost 계산 필요 --> 이후부분은 GA를 믿어보쟈 @_@ !!

        temp = new_path_find(sub_route, instance, instance_list, costs)
        if temp:
            path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs = temp
        # 추가(차량 수 제약)
        #if len(route) > max_vehicle: return(0.1e-50,)
        # sub_route_time_cost = 0
        # sub_route_distance = 0
        # elapsed_time = 0
        # last_customer_id = 0  # 숫자 0인지 origin 인지 (origin 으로 해야할듯)

        #
        # # final_route, sub_route_distance, sub_route_time_cost, sub_route_transport_cost = sub_route_to_minimum_cost_path([1,2,3,4], instance, instance_list=instance_list)
        # dynamic_final_route, dynamic_sub_route_distance, dynamic_sub_route_time_cost, dynamic_sub_route_transport_cost = sub_route_to_minimum_cost_path(sub_route, instance, instance_list=instance_list, costs=costs)
        #
        # # Final route 에 ODODOD의 케이스와의 비교처리 부분이 여기 들어가면 됨
        # fixed_final_route, fixed_sub_route_distance, fixed_sub_route_time_cost, fixed_sub_route_transport_cost = get_fixed_route_result(sub_route, instance, instance_list, costs, is_odod=True)
        #
        # if dynamic_sub_route_time_cost <= fixed_sub_route_time_cost: # Dynamic 채택
        #     sub_route_time_cost = dynamic_sub_route_time_cost
        #     sub_route_distance = dynamic_sub_route_distance
        # else: # Fixed 채택
        #     sub_route_time_cost = fixed_sub_route_time_cost
        #     sub_route_distance = fixed_sub_route_distance

        # sub_route_transport_cost = init_cost + unit_cost * sub_route_distance # 운영비용
        # Obtain sub-route cost
        # sub_route_cost = sub_route_time_cost + sub_route_transport_cost (차량 수에 따른 추가 비용)
        # sub_route_cost = sub_route_time_cost + sub_route_transport_cost

        # Update total cost
        total_cost = total_cost + sub_route_costs
        total_distance += sub_route_distance
    #fitness = 1.0 / total_cost
    fitness = 1.0 / total_distance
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


def run_gavrptw(instance_name, unit_cost, init_cost, wait_cost, delay_cost, ind_size, pop_size, cx_pb, mut_pb, n_gen, export_csv=False, customize_data=False):
    '''gavrptw.core.run_gavrptw(instance_name, unit_cost, init_cost, wait_cost, delay_cost, ind_size, pop_size, cx_pb, mut_pb, n_gen, export_csv=False, customize_data=False)'''
    from deap import base, creator, tools
    if customize_data: json_data_dir = os.path.join(BASE_DIR, 'data', 'json_customize')
    else: json_data_dir = os.path.join(BASE_DIR, 'data', 'json')

    json_file = os.path.join(json_data_dir, f'{instance_name}.json')
    instance = load_instance(json_file=json_file)
    if instance is None: return
    costs = [unit_cost, init_cost, wait_cost, delay_cost]
    creator.create('FitnessMax', base.Fitness, weights=(1.0, ))
    creator.create('Individual', list, fitness=creator.FitnessMax)
    toolbox = base.Toolbox()
    # Attribute generator
    ind_list = list(filter(lambda x: 'customer' in x, [k for k in instance]))
    for key in ind_list:
        instance[key]['origin'] = int(key.split('_')[1].split('000')[0])
    ind_size = len(ind_list) # customer_X 의 개수 전체
    # toolbox.register('indexes', random.sample, range(1, ind_size + 1), ind_size) # 개수 ?? 여기서 뭔가 처리하는듯함
    toolbox.register('indexes', random.sample, range(0, ind_size ), ind_size) # individuals 에 들어있는 숫자 범위 ?? 여기서 뭔가 처리하는듯함
    # Structure initializers
    toolbox.register('individual', tools.initIterate, creator.Individual, toolbox.indexes)
    toolbox.register('population', tools.initRepeat, list, toolbox.individual)
    # Operator registering
    toolbox.register('evaluate', eval_vrptw, instance=instance, unit_cost=unit_cost, init_cost=init_cost, wait_cost=wait_cost, delay_cost=delay_cost, instance_list= ind_list, costs=costs)
    toolbox.register('select', tools.selRoulette)
    toolbox.register('mate', cx_partially_matched)
    toolbox.register('mutate', mut_inverse_indexes)
    pop = toolbox.population(n=pop_size)
    # Results holders for exporting results to CSV file
    csv_data = []
    print('Start of evolution')

    # fitnesses = list(map(toolbox.evaluate, pop))
    fitnesses = list()
    for pop_i in tqdm(pop, bar_format='{desc:<5.5}{percentage:3.0f}%|{bar:10}{r_bar}'):
        fitnesses.append(toolbox.evaluate(pop_i))
    # # HJ: For multiprocessing
    # n_cpu = os.cpu_count() // 2
    # pool = multiprocessing.Pool(n_cpu)
    # # Evaluate the entire population
    # slicing_length = len(pop)//n_cpu
    # results = pool.starmap(
    #     toolbox.evaluate, [ [pop [slicing_length * i_cpu : slicing_length * (i_cpu+1)], instance, unit_cost, init_cost, wait_cost, delay_cost, ind_list, costs] for i_cpu in range(n_cpu) ]
    # )
    # pool.close()
    # pool.join()
    # fitnesses = list(chain.from_iterable(results))
    # # HJ: For multiprocessing
    generation_break_checker = []
    for ind, fit in zip(pop, fitnesses):
        ind.fitness.values = fit
    print(f'  Evaluated {len(pop)} individuals')
    # Begin the evolution
    start_time = time.time()
    for gen in range(n_gen):
        print(f"{gen} generation Start time: {time.time() - start_time}")
        print(f'-- Generation {gen} --')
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

        fitnesses = list()
        for pop_i in tqdm(invalid_ind, bar_format='{desc:<5.5}{percentage:3.0f}%|{bar:10}{r_bar}'):
            fitnesses.append(toolbox.evaluate(pop_i))

        for ind, fit in zip(invalid_ind, fitnesses):
            ind.fitness.values = fit
        print(f'  Evaluated {len(invalid_ind)} individuals')
        # The population is entirely replaced by the offspring
        pop[:] = offspring
        # Gather all the fitnesses in one list and print the stats
        fits = [ind.fitness.values[0] for ind in pop]
        length = len(pop)
        mean = sum(fits) / length
        sum2 = sum([x**2 for x in fits])
        std = abs(sum2 / length - mean**2)**0.5
        print(f'  Min {min(fits)}')
        print(f'  Max {max(fits)}')
        print(f'  Avg {mean}')
        print(f'  Std {std}')
        # Write data to holders for exporting results to CSV file

        # HJ: Generation마다 best에 대한 출력을 해보자 start
        best_ind = tools.selBest(pop, 1)[0]
        total_cost = 0
        fixed_total_cost = 0
        best_sub_paths = []
        best_route = ind2route(best_ind, instance, ind_list, costs)
        for idx_best, best_sub_route in enumerate(best_route):
            temp = new_path_find(best_sub_route, instance, ind_list, costs)
            if temp:
                # path, route_distance, route_travel_time_costs, route_operating_costs, route_costs, total_wait_costs, total_detoured_costs
                path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, sub_route_wait_costs, sub_route_detoured_costs = temp
                total_cost = total_cost + sub_route_costs
                best_sub_paths.append(path)
                print(f"Sub_Route_{idx_best}: {best_sub_route}, Cost: {sub_route_costs}")
                print(f"Sub_Route_Wait_Cost: {sub_route_wait_costs}")
                print(f"Sub_Route_Detoured_Cost: {sub_route_detoured_costs}")
                print(f"Sub_Path_{idx_best}: {' -> '.join(list(map(str, path)))}")
                print(f"Sub_Route_Distance: {sub_route_distance}")
        print(f"Total_Cost: {total_cost}") # , if 0 mean 아직 generation이 제대로 뻗어나가지못해 나온 path가 없는듯함..

        if len(generation_break_checker)>20 and sum(generation_break_checker[-4:])//len(generation_break_checker[-4:]) * 0.98 < total_cost:
            # 적어도 10번은 무조건 진행할 수 있도록  && 마지막 3번의 평균의 95% cost보다, 현재의 cost가 크다면 (generation이 잘 진행되고있지 못하다고 판단된다면) : break
            break
        generation_break_checker.append(total_cost)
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
    print('-- End of (successful) evolution --')
    best_ind = tools.selBest(pop, 1)[0]
    print(f'Best individual: {best_ind}')
    print(f'Fitness: {best_ind.fitness.values[0]}')
    print(f'Total cost: {1 / best_ind.fitness.values[0]}')
    # print_route(ind2route(best_ind, instance, instance_list=ind_list))

    total_cost = 0
    fixed_total_cost=0
    best_route = ind2route(best_ind, instance, ind_list, costs)
    best_sub_paths = []
    best_fixed_paths=[]
    print(f'HJ Changed output Print\n')
    for idx_best, best_sub_route in enumerate(best_route):
        print(f"\n")
        # final_route, sub_route_distance, sub_route_time_cost, sub_route_transport_cost = sub_route_to_minimum_cost_path(best_sub_route, instance, ind_list, costs=costs)
        temp = new_path_find(best_sub_route, instance, ind_list, costs)
        path, sub_route_distance, travel_time_costs, operating_costs, sub_route_costs, sub_route_wait_costs, sub_route_detoured_costs = temp
        # Obtain sub-route cost
        # sub_route_cost = sub_route_time_cost + sub_route_transport_cost + len(best_route) * 10
        # Update total cost

        total_cost = total_cost + sub_route_costs
        best_sub_paths.append(path)
        print(f"Sub_Route_{idx_best}: {best_sub_route}, Cost: {sub_route_costs}")
        print(f"Sub_Path_{idx_best}: {  ' -> '.join(list(map(str, path))) }")
        print(f"Sub_Route_Wait_Cost: {sub_route_wait_costs}")
        print(f"Sub_Route_Detoured_Cost: {sub_route_detoured_costs}")
        print(f"Sub_Route_Distance: {sub_route_distance}")
        print(f"Sub_Route_Total_Cost: {sub_route_costs}")

        # fixed_final_route, fixed_sub_route_distance, fixed_sub_route_time_cost, fixed_sub_route_transport_cost = get_fixed_route_result(best_sub_route, instance, ind_list, costs, is_odod=True)
        # # Obtain sub-route cost
        # fixed_sub_route_cost = fixed_sub_route_time_cost + fixed_sub_route_transport_cost + len(best_route) * 10
        # # Update total cost
        # fixed_total_cost = fixed_total_cost + fixed_sub_route_cost
        # best_fixed_paths.append(fixed_final_route)
        # print(f"FIXED_Sub_Route_{idx_best}: {best_sub_route}, Cost: {fixed_sub_route_cost}")
        # print(f"FIXED_Sub_Path_{idx_best}: {' -> '.join(list(map(str, fixed_final_route)))}")


    if export_csv:
        csv_file_name = f'{instance_name}_uC{unit_cost}_iC{init_cost}_wC{wait_cost}_dC{delay_cost}_iS{ind_size}_pS{pop_size}_cP{cx_pb}_mP{mut_pb}_nG{n_gen}.csv'
        csv_file = os.path.join(BASE_DIR, 'results', csv_file_name)
        print(f'Write to file: {csv_file}')
        make_dirs_for_file(path=csv_file)
        if not exist(path=csv_file, overwrite=True):
            with io.open(csv_file, 'wt', encoding='utf-8', newline='') as file_object:
                fieldnames = [
                    'generation',
                    'evaluated_individuals',
                    'min_fitness',
                    'max_fitness',
                    'avg_fitness',
                    'std_fitness',
                ]
                writer = DictWriter(file_object, fieldnames=fieldnames, dialect='excel')
                writer.writeheader()
                for csv_row in csv_data:
                    writer.writerow(csv_row)



def ind2route_original_changed_version(individual, instance, instance_list=[]):
    '''gavrptw.core.ind2route(individual, instance)'''
    route = []
    vehicle_capacity = instance['vehicle_capacity']
    depart_due_time = instance['depart_dest']['due_time']
    # Initialize a sub-route
    sub_route, vehicle_load, arrival_time,  elapsed_time, last_customer_id  = [], 0,0,0,0
    reversed_individuals = list(reversed(individual))
    dist_matrix = instance['distance_matrix']
    idx = 0
    while idx < len(reversed_individuals) - 1:
        customer_id_1 = individual[idx]
        instance_index_1 = instance_list[customer_id_1]
        instance_customer_1 = instance[instance_index_1]
        demand = instance_customer_1['demand']
        updated_vehicle_load = vehicle_load + demand
        depart_ind_time = instance_customer_1['due_time']
        service_time = instance_customer_1['service_time']
        return_time = dist_matrix[instance_customer_1['destination']][-1]
        updated_elapsed_time = elapsed_time + dist_matrix[instance_customer_1['origin']][instance_customer_1['destination']] + service_time + return_time
        updated_arrival_time = arrival_time + dist_matrix[instance_customer_1['origin']][instance_customer_1['destination']] + service_time
        # 이 위에까지 수행함으로써 1->3 짜리 demand가 있는 customer를 태울지 결정함
        if (updated_vehicle_load <= vehicle_capacity) and (updated_elapsed_time <= depart_due_time) and (updated_arrival_time <= depart_ind_time): # 1->3 짜리 demand의 customer를 수용할 수 있음
            if idx%2==1: continue
            else:
                if idx == len(individual)-1: # 2개씩 보았을 때, 마지막 1개만 남은경우,
                    pass
                else: # 2개씩 보는 중 \\ 1->3 & 2->4 가 나온 상황
                    customer_id_1,customer_id_2 = individual[idx], individual[idx+1]
                    instance_index_1, instance_index_2 = instance_list[customer_id_1], instance_list[customer_id_2]
                    instance_customer_1, instance_customer_2 = instance[instance_index_1], instance[instance_index_2]
                    바로가는코스_1324 = dist_matrix[instance_customer_1['origin']][instance_customer_1['destination']] + dist_matrix[instance_customer_1['destination']][instance_customer_2['origin']] + dist_matrix[instance_customer_2['origin']][instance_customer_2['destination']]
                    코스1234 = dist_matrix[instance_customer_1['origin']][instance_customer_2['origin']] + dist_matrix[instance_customer_2['origin']][instance_customer_1['destination']] + dist_matrix[instance_customer_1['destination']][instance_customer_2['destination']]
                    코스1243 = dist_matrix[instance_customer_1['origin']][instance_customer_2['origin']] + dist_matrix[instance_customer_2['origin']][instance_customer_2['destination']] + dist_matrix[instance_customer_2['destination']][instance_customer_1['destination']]

                    if 바로가는코스_1324 <= depart_due_time: # 다음거 잇고 지하철역으로 뛰어도 도착한다
                        if vehicle_load + instance_customer_1['demand'] + instance_customer_2['demand'] <= vehicle_capacity and 코스1234 <= 바로가는코스_1324: # 용량허용 & 최소시간이 1234가 더 짧은 경우
                            pass # 코스 1234 를 처리하는 경우로 코딩하면됨
                        elif vehicle_load + instance_customer_1['demand'] + instance_customer_2['demand'] <= vehicle_capacity and 코스1243 <= 바로가는코스_1324: # 용량허용 & 최소시간이 1243이 더 짧은 경우
                            pass # 코스 1243 를 처리하는 경우로 코딩하면됨
                        else: # 코스 1324를 처리하는 경우로 코딩하면됨
                            pass
                    else: pass

        else: # 1->3 짜리 customer를 수용할 수 없음
            # Save current sub-route
            route.append(sub_route)

            # Initialize a new sub-route and add to it --> 새 차가 와서 1->3을 수용한 상황
            sub_route = [instance_customer_1['origin'], instance_customer_1['destination']]  # 힘내라 태완!
            vehicle_load = instance_customer_1['demand']
            elapsed_time = dist_matrix[0][instance_customer_1['origin']] + instance_customer_1['service_time'] + dist_matrix[instance_customer_1['origin']][instance_customer_1['destination']]  # origin에서 custom_id 위치까지 distance + service time계산하는 코드
            arrival_time = arrival_time # 20240216 이거 지금 한번 짚고 넘어가야함 --HJ


    # for idx, customer_id in enumerate(individual):
        customer_id = individual[idx]
        # Update vehicle load
        instance_index, instance_index_next = instance_list[customer_id], instance_list[customer_id]
        instance_customer = instance[instance_index]# instance[f'customer_{customer_id}']
        customer_current, customer_destination = list(map(int, instance_index.split('_')[1].split('000')))
        demand = instance_customer['demand'] # current의 demand (용량에 추가될것)

        updated_vehicle_load = vehicle_load + demand # 지금의 용량
        # Update elapsed time
        depart_ind_time = instance_customer['due_time']

        service_time = instance_customer['service_time']

        # return_time = dist_matrix[customer_current][-1]  ## 0: Origin, -1: Dest
        return_time = dist_matrix[customer_destination][-1]  ## 0: Origin, -1: Dest
        updated_elapsed_time = elapsed_time + dist_matrix[last_customer_id][customer_current] + service_time + return_time
        # updated_elapsed_time += dist_matrix[customer_current][customer_destination] # next position으로 이동하는 시간만큼 더해줌 --> 현재 customer_destination 에 도착한상황
        updated_arrival_time = arrival_time + dist_matrix[last_customer_id][customer_current] + service_time
        # updated_arrival_time += dist_matrix[customer_current][customer_destination] # next position으로 이동하는 시간만큼 더해줌 --> 현재 customer_destination 에 도착한상황
        # Validate vehicle load and elapsed time
        # if (updated_vehicle_load <= vehicle_capacity) and (updated_elapsed_time <= depart_due_time):

        if (updated_vehicle_load <= vehicle_capacity) and (updated_elapsed_time <= depart_due_time) and (updated_arrival_time <= depart_ind_time):
            # Add to current sub-route
            sub_route.append(customer_current)
            vehicle_load = updated_vehicle_load
            elapsed_time = updated_elapsed_time - return_time
            arrival_time = updated_arrival_time

        else:
            # Save current sub-route
            route.append(sub_route)
            # Initialize a new sub-route and add to it
            sub_route = [customer_current] # 힘내라 태완!
            vehicle_load = demand
            elapsed_time = dist_matrix[0][customer_current] + service_time # origin에서 custom_id 위치까지 distance + service time계산하는 코드
            arrival_time = arrival_time

        # Update last customer ID

        last_customer_id = customer_current # customer1[origin], customer2[dest] .... 이런 식으로 가능?
    if sub_route != []:
        # Save current sub-route before return if not empty

        route.append(sub_route)

    return route
