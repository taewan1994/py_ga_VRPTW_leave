# -*- coding: utf-8 -*-

'''text2json_customize.py'''

from gavrptw.utils_hj import text2json, text2json_new


def main():
    '''main()'''
    # text2json(customize=True)
    #jsonname='hj_2' # 앞으로 쓸 커스텀 데이터 (DEST있는) 에서는 Customized_Data_XXXXX.txt 의 XXXXX부분만 여기 적어주면 됨
    jsonname='tw_sample_7x7_1' # 앞으로 쓸 커스텀 데이터 (DEST있는) 에서는 Customized_Data_XXXXX.txt 의 XXXXX부분만 여기 적어주면 됨
    #jsonname='tw_sample_7x7_route1' # 앞으로 쓸 커스텀 데이터 (DEST있는) 에서는 Customized_Data_XXXXX.txt 의 XXXXX부분만 여기 적어주면 됨
    text2json_new(customize=True, json_name=jsonname)


if __name__ == '__main__':
    main()
