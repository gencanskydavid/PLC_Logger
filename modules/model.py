#!/usr/bin/env python
# coding: utf-8

# In[ ]:

import glob
from datetime import datetime
import pandas as pd
import os.path

#Morning shift 6:00 - 14:00 (5:45 - 13:45)
#Afternoon shift 14:00 - 21:59 (13:45 - 21:45)
#Night shift 22:00 - 5:59

class Model(object):
    def __init__(self):
        self.path = "C:\ShareData"
        self.shifts = ["afternoon", "morning", "night"]
        self.files = []
        self.df_files = None
        self.model_filter = None
        self.process_filter = None
        self.df_process_unique = []
        self.df_model_unique = []
        self.df_info = None
        self.df_info_errors = None

    def change_path(self, path):
        self.path = path
        self.files_find()
        self.files_extract_info()

    def files_find(self):
        # Find all csv files in specified path
        if os.path.isdir(self.path):
            path = os.path.join(self.path, r'Process*\EasyProgram\Production inf\*\ProdLog\*\*.csv')
            self.files = glob.glob(path, recursive=True)
        else:
            self.files = None

    def set_start_date(self, start_date):
        # Set to midnight to show all records from that day
        self.start_date = datetime.strptime(start_date, "%d.%m.%Y")
        self.start_date = self.start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        #self.files_extract_info()

    def set_end_date(self, end_date):
        # Set to midnight to show all records from that day
        self.end_date = datetime.strptime(end_date, "%d.%m.%Y")
        self.end_date = self.end_date.replace(hour=23, minute=59, second=59, microsecond=999999)
        #self.files_extract_info()

    def files_extract_info(self):
        if self.files:
            # Extract information from files
            columns = ["path", "date", "model", "process"]
            df_files = pd.DataFrame(self.files)
            df_files[0] = df_files[0].str.split("\\")
            df_files[1] = df_files[0].str[-1].str[-10:-4]
            df_files[1] = pd.to_datetime(df_files[1], format="%y%m%d")
            df_files[2] = df_files[0].str[-4]
            df_files[3] = df_files[0].str[-7]
            df_files.columns = columns
            self.df_files = df_files
            self.df_process_unique = self.df_files["process"].unique().tolist()
            self.df_model_unique = self.df_files["model"].unique().tolist()
        else:
            self.df_files = None
            self.df_process_unique = []
            self.df_model_unique = []

    def load(self):
        self.files_find()
        self.files_extract_info()
        #Todo apply filters in one method?
        self.files_filter_date()
        self.files_filter_process()
        self.files_filter_model()
        #self.files_filter_shift() #TODO files_filter_shift
        self.files_load()

    def files_filter_date(self):
        # Filter files - Select only files from start date (included) to end date (included)
        if self.df_files is not None:
            self.df_files = self.df_files[(self.df_files['date'] >= self.start_date) & (self.df_files['date'] <= self.end_date)]

    def files_filter_model(self):
        # Filter files - Select models
        if self.model_filter and self.df_files is not None:
            self.df_files = self.df_files[~self.df_files['model'].isin(self.model_filter)]

    def files_filter_process(self):
        # Filter files - Select process
        if self.process_filter and self.df_files is not None:
            self.df_files = self.df_files[~self.df_files['process'].isin(self.process_filter)]

    def files_filter_shift(self):
        pass

    def files_load(self):
        # Load csv files from df_files
        self.df_info = None
        self.df_info_errors = None
        if self.df_files is None:
            return
        dfs = []
        names = ["date", "event_code", "event_text", "param1", "param2","param3"]

        for row in self.df_files.iterrows():
            path = '\\'.join(row[1]["path"])  # Build path from list
            df = pd.read_csv(path, names=names, header=None, delimiter=',', encoding='utf-16', engine='python',
                             na_values=["Nan", "None"])
            df["model"] = row[1].model  # Keep model info from files df
            df["process"] = row[1].process  # Keep process info from files df
            df["date"] = pd.to_datetime(df['date'], format="%y/%m/%d %H:%M:%S") # Convert date to datetime
            dfs.append(df)

        if dfs:
            self.df_info = pd.concat(dfs, ignore_index=True)
            self.df_info_errors = self.df_info[(self.df_info ["event_code"] == "E03")]
            self.df_info_production = self.df_info[(self.df_info ["event_code"] == "E1")]









