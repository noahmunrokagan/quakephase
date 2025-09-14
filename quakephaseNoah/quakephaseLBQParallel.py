import obspy
import seisbench.util as sbu
import pandas as pd
import numpy as np
from .load_MLmodel_LBQ import load_MLmodel
from .xprob import prob_ensemble
from .streamprocess import stfilter, check_compile_stream, expend_trace, sbresample
from .pfinput import load_check_input
from .xpick import get_picks
import gc
from obspy import Stream

import dask
from dask import delayed, compute
from dask.distributed import Client

def load_models(paras):
    phasemodels = []
    for imodel in paras['MLmodel']:
        for irescaling in paras['rescaling']:
            phasemodels.append(load_MLmodel(model_id=imodel, rescaling_rate=irescaling, 
                                            overlap_ratio=paras['overlap_ratio'], blinding=None))
    Nmlmd = len(paras['MLmodel'])
    Nresc = len(paras['rescaling'])
    if (len(phasemodels)) != Nmlmd * Nresc:
        raise ValueError("ML models were not loaded properly")
    return phasemodels

def apply(data, file_para='parameters.yaml'):
    paras = load_check_input(file_para=file_para)
    phasemodels = load_models(paras)
    output = {}
    if (paras['output'].lower() == 'prob') or (paras['output'].lower() == 'all'):
        output['prob'] = obspy.Stream()
    if (paras['output'].lower() == 'pick') or (paras['output'].lower() == 'all'):
        output['pick'] = []
    if not isinstance(data, (obspy.Stream)):
        raise ValueError(f"Input datatype is not an obspy stream, it is: {type(data)}")    
    station_list = list(set(itr.stats.station for itr in data))
    client = Client()

    def process_station(istation, data, phasemodels, paras):
        istream = check_compile_stream(data.select(station=istation))
        ioutput = apply_per_station(istream, phasemodels, paras)
        prob_trace = ioutput['prob'] if (paras['output'].lower() == 'prob') or (paras['output'].lower() == 'all') else None
        pick_list = ioutput['pick'] if (paras['output'].lower() == 'pick') or (paras['output'].lower() == 'all') else None
        del ioutput
        del istream
        gc.collect()
        return prob_trace, pick_list
    
    tasks = [delayed(process_station)(istation, data, phasemodels, paras) for istation in station_list]
    results = compute(*tasks)
    output = {'prob': Stream(), 'pick': []}
    for prob_trace, pick_list in results:
        if prob_trace is not None:
            output['prob'] += prob_trace
        if pick_list is not None:
            output['pick'].extend(pick_list)
    client.close()
    if (paras['output'].lower() == 'pick') or (paras['output'].lower() == 'all'):
        output['pick'] = sbu.PickList(sorted(output['pick']))
        if paras['pick']['format'] is None:
            pass
        elif paras['pick']['format'].lower() == 'list':
            output['pick'] = [ipick.__dict__ for ipick in output['pick']]
        elif paras['pick']['format'].lower() == 'dict':
            output['pick'] = [ipick.__dict__ for ipick in output['pick']]
            output['pick'] = {k: [d[k] for d in output['pick']] for k in output['pick'][0]}
        elif paras['pick']['format'].lower() == 'dataframe':
            output['pick'] = [ipick.__dict__ for ipick in output['pick']]
            output['pick'] = pd.DataFrame(output['pick'])
    return output

def apply_per_station(istream, phasemodels, paras):
    probs_all = []
    for imodel in phasemodels:
        predictionWindowLength = imodel.in_samples / float(imodel.sampling_rate)
        for ifreq in paras['frequency']:
            if ('auto_expend' in paras['data']):
                predictionWindowLength_used = predictionWindowLength * paras['data']['auto_expend']['window_ratio']
                trace_expended = False
                itrace_starttime_min = istream[0].stats.starttime
                itrace_endtime_max = istream[0].stats.endtime
                for itrace in range(istream.count()):
                    if istream[itrace].stats.starttime < itrace_starttime_min:
                        itrace_starttime_min = istream[itrace].stats.starttime
                    if istream[itrace].stats.endtime > itrace_endtime_max:
                        itrace_endtime_max = istream[itrace].stats.endtime
                    if (istream[itrace].stats.endtime - istream[itrace].stats.starttime) < predictionWindowLength_used:
                        istream[itrace] = expend_trace(trace=istream[itrace], window_in_second=predictionWindowLength_used, method=paras['data']['auto_expend']['method'])
                        trace_expended = True
            if (isinstance(ifreq, (list))):
                stfilter(istream, fband=ifreq)
            iprob = imodel.annotate(stream=istream)
            if ('auto_expend' in paras['data']) and (trace_expended):
                iprob.trim(starttime=itrace_starttime_min, endtime=itrace_endtime_max, nearest_sample=True)
            probs_all.append(iprob)
    Nfreq = len(paras['frequency'])
    assert(len(probs_all)==len(phasemodels)*Nfreq)
    if len(probs_all) == 1:
        prob = probs_all[0]
        if paras['prob_sampling_rate'] is not None:
            sbresample(stream=prob, sampling_rate=paras['prob_sampling_rate'])
    else:
        for iprob in probs_all:
            for itrace in iprob:
                if (itrace.count()==0): iprob.remove(itrace)
        probs_all = [iprob for iprob in probs_all if iprob.count()>0]
        if len(probs_all) > 1:
            prob = prob_ensemble(probs_all=probs_all, method=paras['ensemble'], sampling_rate=paras['prob_sampling_rate'])
        else:
            prob = probs_all[0]
            if paras['prob_sampling_rate'] is not None:
                sbresample(stream=prob, sampling_rate=paras['prob_sampling_rate'])
    ioutput = {}
    if (paras['output'].lower() == 'prob') or (paras['output'].lower() == 'all'):
        ioutput['prob'] = prob
    if (paras['output'].lower() == 'pick') or (paras['output'].lower() == 'all'):
        ioutput['pick'] = get_picks(prob=prob, paras=paras)
    return ioutput
