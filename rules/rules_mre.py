"""Define DICOM labeling rules and supported MRE contrast groups.

THEORY OF OPERATION.
Every file will be evaluated against RULES to get labels:
    Rules will attempt to classify an image as MRE Mag, or PDFF, etc.
Groups of related data are formed by seeing which data with certain labels
    meet grouping criteria.
    Examples:
    mre_mag and mre_phs labeled data in single_series --> 2dmre (--> .mmdi2d)
    mmdi mag, phs, stiff, conf, wave with mmdi_uids --> 2dmre (--> .acl1)
    pdff and water with series times < 10s apart --> f/w (--> .acl1)
    ** Note that additional QC checks may be involved, such as making sure 
    ** number of pdff images == number of water images,
    ** or that the slice locations match up.



A RULE is a dictionary with that applies a label to a pydicom Dataset.
Rules elements:
    ``name``: descriptive, for traceability only
    ``rules``: a list of operations that return true or false.
    ``criteria``: what rules must apply, usually 'all' or 'any'
    ``action`` callable. Add ``label`` attribute 

Ensure that your rules are included in MRE_RULES_2D or MRE_RULES_3D so 
it reaches MRE_RULES, the default list of all rules.

SECONDARY LABELING:
Series such as GE and MAYO MRE have no distinction between mag and phs,
requiring a secondary step to classify them.  This is achieved by applying
a special lable that is picked up by MRE_SECONDARY_LABELING and handled
by the corresponding functions in main.py.

DEFINITIONS and SUPPORTED_DEFINITIONS:
A group of related data is combined in a DEFINITION that describes what labels 
must be present, along with some descriptions for saving the data in an appropriate
digest.
    '<required_label>': MreLabelDef('<digest_label>', is_required, has_timepoints)

Register a DEFINITION in SUPPORTED_DEFINITIONS with its target output type:
    (MRE_ALC1_DEFINITIONS, DigestType.ALC1, RelatedMatchers.series_time_3d),
    (MRE_MMDI3V_DEFINITIONS, DigestType.MMDI3V, RelatedMatchers.series_time),
    (MRE_MMDI2D_DEFINITIONS, DigestType.MMDI2D, RelatedMatchers.series_time),

"""

from dataclasses import dataclass
from enum import Enum

from hepsort.digest import DigestType

from pydicom import Dataset


class RelatedMatchers(Enum):
    """Policies for grouping related MRE series."""

    series_time_3d = "series_time_3d"
    series_time = "series_time"
    single_series = "single_series"
    mmdi_uid = "mmdi_uid"


@dataclass(frozen=True)
class MreLabelDef:
    """Maps a hepsort label to its ALC key string and output behavior.
    
    alc - tag name in alc file
    required - this tag is required to create a dataset (false = optional)
    has_timepoints - this data has timepoint multiplicity for write-out
    defines_offsets - this data is used to calculate n_t

    """
    
    alc: str
    required: bool
    has_timepoints: bool
    defines_offsets: bool = False


MRE_PRIVATE_TAGS = {
    'GESequence': (0x0019,0x109c),
    'GEpolarizations_epi': (0x0019,0x107e),
    'GEpolarizations_gre': (0x0019,0x10f2),
    'Siemens_N_Polarizations': (0x0021,0x118e),
    'MMDI_InputSeriesUID': (0x3713,0x1181),
    'MMDI_StiffnessSeriesUID': (0x3713,0x1182),
    'MMDI_StiffnessCheckeredSeriesUID': (0x3713,0x1183),
    'MMDI_LossModulusSeriesUID': (0x3713,0x1184),
    'MMDI_StorageModulusSeriesUID': (0x3713,0x1185),
    'MMDI_AttenuationSeriesUID': (0x3713,0x1186),
    'MMDI_RgbStiffness8kPaSeriesUID': (0x3713,0x1187),
    'MMDI_RgbStiffness8kPaCheckeredSeriesUID': (0x3713,0x1188),
    'MMDI_RgbStiffness20kPaSeriesUID': (0x3713,0x1189),
    'MMDI_RgbStiffness20kPaCheckeredSeriesUID': (0x3713,0x118a),
    'MMDI_WaveSeriesUID': (0x3713,0x118b),
    'MMDI_RgbWaveSeriesUID': (0x3713,0x118c),
    'MMDI_ConfidenceSeriesUID': (0x3713,0x118d),
    'MMDI_RmsMagnitudeSeriesUID': (0x3713,0x118e),
    'MMDI_QuantSeriesUID': (0x3713,0x118f),
}

MMDI_PRIVATE_TAGS_FOR_UID_MATCH = [
    'MMDI_InputSeriesUID',
]

MMDI_PRIVATE_TAGS_FOR_UID_MATCH_QC = [
    'MMDI_StiffnessSeriesUID',
    'MMDI_WaveSeriesUID',
    'MMDI_ConfidenceSeriesUID',
    'MMDI_QuantSeriesUID',
]



## DEFINITIONS 
# MreLabelDef of the structure
#('label_in_alc_file', required:bool, has_timepoints:bool, [optional] defines_offsets:bool)

MRE_MMDI2D_DEFINITIONS = {
    'mre_mag': MreLabelDef('mre.mag',   True,  True),
    'mre_phs': MreLabelDef('mre.phs',   True,  True, defines_offsets=True),
    'stiff':   MreLabelDef('mre.stiff', False, False),
    'conf':    MreLabelDef('mre.conf',  False, False),
    'wave':    MreLabelDef('mre.wave',  False, True),
}

# MMDI3V accepts either a magnitude/phase pair or a GE IQ series.
# These are alternative input forms; do not combine their required labels.
# Dedicated 3D labels keep these inputs separate from 2D MRE and from
# derived 3D results. The MMDI3V writer emits paths, not ALC keys.
MRE_MMDI3V_DEFINITIONS = {
    '3dmre_mag': MreLabelDef('mre.mag', True, True),
    '3dmre_phs': MreLabelDef('mre.phs', True, True),
}

MRE_MMDI3V_IQ_DEFINITIONS = {
    '3v_iq': MreLabelDef('mre.iq', True, True),
}


# ALC1 definitions.
# 2D MRE no longer allows alc1 with just mag/phs (and offline MMDI)
# ALC1 must define all contrasts required by ALEC
MRE_ALC1_DEFINITIONS = {
    'mmdi_mag':   MreLabelDef('mre.mag',   True, True),
    'mmdi_phs':   MreLabelDef('mre.phs',   True, True, defines_offsets=True),
    'mmdi_stiff': MreLabelDef('mre.stiff', True, False),
    'mmdi_conf':  MreLabelDef('mre.conf',  True, False),
    'mmdi_wave':  MreLabelDef('mre.wave',  True, True),
}

MRE3D_ALC1_DEFINITIONS = {
    '3dmre_mag_rms': MreLabelDef('mre.mag',     True,  True),
    '3dmre_phs_z':   MreLabelDef('mre.phs',     True,  True, defines_offsets=True),
    '3dmre_stiff':   MreLabelDef('mre.stiff',   True,  False),
    '3dmre_conf':    MreLabelDef('mre.conf',    True,  False),
    '3dmre_storage': MreLabelDef('mre.storage', False, False),
    '3dmre_loss':    MreLabelDef('mre.loss',    False, False),
    '3dmre_divergence': MreLabelDef('mre.divergence',  False, False),
    '3dmre_attenuation': MreLabelDef('mre.attenuation', False, False),
    '3dmre_volumetric_strain': MreLabelDef('mre.volumetric_strain', False, False),
}

# Entries are (label definitions, digest type, related-series matching policy).
# ALC1 must precede MMDI2D, which requires a subset of its contrasts.
# Result maps can have fewer offsets than mag/phs: compare slice coverage.
# Input pairs compare slice counts; IQ is matched within a single series only.
## NOTE: definitions will be parsed in the listed order, and once data matches
## it is removed from the pool (so first match narrows the remaining data for
## subsequent matches).  For this reason, the most assured DEFs are first
## like MMDI UID and single-series matches.
SUPPORTED_DEFINITIONS = (
    (MRE_ALC1_DEFINITIONS,      DigestType.ALC1,   RelatedMatchers.mmdi_uid),
    (MRE_MMDI3V_IQ_DEFINITIONS, DigestType.MMDI3V, RelatedMatchers.single_series),
    (MRE_MMDI2D_DEFINITIONS,    DigestType.MMDI2D, RelatedMatchers.series_time),
    (MRE3D_ALC1_DEFINITIONS,    DigestType.ALC1,   RelatedMatchers.series_time_3d),
    (MRE_MMDI3V_DEFINITIONS,    DigestType.MMDI3V, RelatedMatchers.series_time_3d),
)


MRE_TIME_RANGE = 5.0


# data tagged as mre_mag and mre_phs will try to be matched together.
# data tagged as mre_ge will go through a secondary step to split in half, first half if phs, second half is mag
# data tagged as mre_iqgre will go through a secondary step to 4 idk + 4 mag + 8 phs
MRE_SECONDARY_LABELING = {
    'mre_ge_addtl_labels': ['mre_ge'], # convert ge_mre to mre_mag and mre_phs
    'mre_iqgre_addtl_labels': ['mre_iqgre'], # convert ge_mre to mre_mag and mre_phs
    'mre_mayoiron_addtl_labels': ['mayo_iron'],
}


def private_value_equals(data:Dataset, tag, value) -> bool:
    data_value = data.get(tag)
    if data_value is None:
        return False
    return data_value.value == value

def private_value_contains(data:Dataset, tag, value) -> bool:
    data_value = data.get(tag)
    if data_value is None:
        return False
    return value in data_value.value

def get_private_float_or_zero(data:Dataset, tag) -> float:
    data_value = data.get(tag, 0)
    try: # in case we got a DataElement
        data_value = data_value.value
    except AttributeError:
        pass
    try:
        return float(data_value)
    except (TypeError, ValueError):
        return 0.0

def append_dataset(data:Dataset, key:str, value:str):
    if data.get(key, None) == None:
        setattr(data, key, [value])
        return
    existing_value = data.get(key)
    if type(existing_value) != list:
        existing_value = [existing_value]
    existing_value.append(value)
    setattr(data, key, existing_value)
    return
    
def parse_siemens_0021_118e(str_data:str) -> list[str]:
    '''
    3D MRE: X_1_1_1_1_1_1_1_1_1_32_1_170_1_1_1_1_1_2_1_32_3_3
    '''
    parts = str_data.split(r"_")
    if len(parts) != 23:
        print(f"WARNING Siemens tag (0021,118e) has {len(parts)} elements, but we expected 23")
    return parts

def get_siemens_polarizations(data:Dataset) -> int:
    '''
    attempts to extract the number of polarizations from siemens
    private tag.
    Returns 1 if  tag is missing (backwards compatibility for 2D WIP)
    Returns 0 if tag is present but does not meet formatting expactations 
    '''
    tag_data = data.get(MRE_PRIVATE_TAGS['Siemens_N_Polarizations'], None)
    if tag_data is None:
        # print(f"Tag is missing, assuming polarizations is 1")
        return 1
    data_split = parse_siemens_0021_118e(tag_data.value)
    try:
        if len(data_split) == 23:
            return int(data_split[-1])
    except:
        # print(f"Could not extract n_polarizations from 0021,118e")
        pass
    return 0

RULES_MMDI2D = [
{   
    'name':'mmdi2d_mag',
    'rules': [
        lambda data: 'MMDI' in data.get('ImageType',''),
        lambda data: 'MAGNITUDE' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mmdi_mag"),
        #setattr(data, "data_source", "seepi_mre"),
    ]
},
{   
    'name':'mmdi2d_phs',
    'rules': [
        lambda data: 'MMDI' in data.get('ImageType',''),
        lambda data: 'PHASE' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mmdi_phs"),
        #setattr(data, "data_source", "seepi_mre"),
    ]
},
{   
    'name':'mmdi2d_stiff',
    'rules': [
        lambda data: 'MMDI' in data.get('ImageType',''),
        lambda data: 'STIFFNESS' in data.get('ImageType',''),
        lambda data: 'CHECKER' not in data.get('ImageType',''),
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mmdi_stiff"),
        #setattr(data, "data_source", "seepi_mre"),
    ]
},
{   
    'name':'mmdi2d_conf',
    'rules': [
        lambda data: 'MMDI' in data.get('ImageType',''),
        lambda data: 'CONFIDENCE' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mmdi_conf"),
        #setattr(data, "data_source", "seepi_mre"),
    ]
},
{   
    'name':'mmdi2d_wave',
    'rules': [
        lambda data: 'MMDI' in data.get('ImageType',''),
        lambda data: 'WAVE' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mmdi_wave"),
        #setattr(data, "data_source", "seepi_mre"),
    ]
},
]


RULES_CANON_MRE=[
# {   'name':'canon_seepi_mre_mag',
#     'rules':func_check_dcm_tags([('Magnitude','in',TAGS['ImageComments'])]),
#     'action':lambda data: setattr(data, "label", "mre_mag")
# },
# {   'name':'canon_seepi_mre_stiff',
#     'rules':func_check_dcm_tags([('Stiffness','in',TAGS['ImageComments'])]),
#     'action':lambda data: setattr(data, "label", "mre_stiff")
# },
# {   'name':'canon_seepi_mre_phs',
#     'rules':func_check_dcm_tags([('PhaseDiff','in',TAGS['ImageComments'])]),
#     'action':lambda data: setattr(data, "label", "mre_phs")
# },

]


RULES_PHILIPS_MRE = [
{   
    'name':'philips_seepi_mre_mag',
    'rules': [
        lambda data: 'ORIGINAL' in data.get('ImageType',''),
        lambda data: 'M' in data.get('ImageType',''),
        lambda data: 'M_SE' in data.get('ImageType',''),
        lambda data: data.get('NumberOfTemporalPositions',0) <= 1, # distinguish from 3D
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_mag"),
        setattr(data, "data_source", "seepi_mre"),
    ]
},
{   'name':'philips_gre_mre_mag',
    'rules': [
        lambda data: 'ORIGINAL' in data.get('ImageType',''),
        lambda data: 'M' in data.get('ImageType',''),
        lambda data: 'FFE' in data.get('ImageType',''),
        lambda data: data.get('NumberOfTemporalPositions',0) <= 1, # distinguish from 3D
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_mag"),
        setattr(data, "data_source", "gre_mre"),
    ]
},
{   'name':'philips_mre_phs', # applies to gre and epi
    'rules': [
        lambda data: 'ORIGINAL' in data.get('ImageType',''),
        lambda data: 'P' in data.get('ImageType',''),
        lambda data: 'MRE' in data.get('ImageType',''),
        lambda data: data.get('NumberOfTemporalPositions',0) <= 1, # distinguish from 3D
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_phs"),
        # setattr(data, "data_source", "seepi_mre"), #phs does not differentiate EPI or GRE
    ]
},
]


RULES_SIEMENS_MRE=[
{   'name':'siemens_gre_mre_mag',
    'rules': [
        lambda data: 'PRIMARY' in data.get('ImageType',''),
        lambda data: 'M' in data.get('ImageType',''),
        lambda data: 'greMR' in data.get('SequenceName','')
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_mag"),
        setattr(data, "data_source", "gre_mre"),
    ]
},
{   'name':'siemens_gre_mre_phs',
    'rules': [
        lambda data: 'PRIMARY' in data.get('ImageType',''),
        lambda data: 'P' in data.get('ImageType',''),
        lambda data: 'WV' not in data.get('ImageType',''),
        lambda data: 'greMR' in data.get('SequenceName','')
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_phs"),
        setattr(data, "data_source", "gre_mre"),
    ]
},
{   'name':'siemens_seepi_mre_mag',
    'rules': [
        lambda data: 'PRIMARY' in data.get('ImageType',''),
        lambda data: 'M' in data.get('ImageType',''),
        lambda data: ('epiMR' in data.get('SequenceName',''))
                or   ('epseM' in data.get('SequenceName','') and 'WIP_e' not in data.get('SequenceName','')) 
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_mag"),
        setattr(data, "data_source", "seepi_mre"),
    ]
},
{   'name':'siemens_epi_mre_phs',
    'rules': [
        lambda data: 'PRIMARY' in data.get('ImageType',''),
        lambda data: 'P' in data.get('ImageType',''),
        lambda data: 'WV' not in data.get('ImageType',''),
        lambda data: ('epiMR' in data.get('SequenceName',''))
                or   ('epseM' in data.get('SequenceName','') and 'WIP_e' not in data.get('SequenceName',''))
    ],
    'criteria': all,
    'action': [
        lambda data: append_dataset(data, "label", "mre_phs"),
        lambda data: setattr(data, "data_source", "seepi_mre"),
    ]
},
{   'name':'siemens_seepi_mre_mag_xa61',
    'rules': [
        lambda data: 'ELASTO' in data.get('ImageType',''),
        lambda data: 'MAGNITUDE' in data.get('ComplexImageComponent',''),
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_mag"),
        setattr(data, "data_source", "seepi_mre"),
    ]
},
{   'name':'siemens_epi_mre_phs_xa61',
    'rules': [
        lambda data: 'ELASTO' in data.get('ImageType',''),
        lambda data: 'PHASE' in data.get('ComplexImageComponent',''),
    ],
    'criteria': all,
    'action': [
        lambda data: append_dataset(data, "label", "mre_phs"),
        lambda data: setattr(data, "data_source", "seepi_mre"),
    ]
},
{   'name':'siemens_seepi_2dwip_mag',
    'rules': [
        lambda data: 'PRIMARY' in data.get('ImageType',''),
        lambda data: 'M' in data.get('ImageType',''),
        lambda data: 'WIP_epseMRE' in data.get('SequenceName',''),
        lambda data: get_siemens_polarizations(data) == 1,
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_mag"),
        setattr(data, "data_source", "seepi_mre"),
    ]
},
{   'name':'siemens_seepi_2dwip_phs',
    'rules': [
        lambda data: 'PRIMARY' in data.get('ImageType',''),
        lambda data: 'P' in data.get('ImageType',''),
        lambda data: 'WV' not in data.get('ImageType',''),
        lambda data: not any(curl in data.get('ImageType','') for curl in ['CX','CY','CZ']),
        lambda data: ('WIP_epseMRE' in data.get('SequenceName','') or ('WIP_e_' in data.get('SequenceName',''))),
        lambda data: get_siemens_polarizations(data) == 1,
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_phs"),
        setattr(data, "data_source", "seepi_mre"),
    ]
},
]


RULES_GE_MRE=[
### standard 2D MRE ###
{   'name':'ge_mre_mrtouch',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'MR-Touch'),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        lambda data: 'DERIVED' not in data.get('ImageType',''), # on-scanner wave and elasto data
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_ge"),
        #setattr(data, "data_source", "seepi_mre"), # need to do this later
    ]
},
]

RULES_MAYO_GE = [
{   'name':'mayo_ge_fgre_mre',
    'rules': [
        lambda data: private_value_contains(data,MRE_PRIVATE_TAGS['GESequence'],'fgremre'),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        lambda data: 'SECONDARY' not in data.get('ImageType',''), # on-scanner wave data
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_ge"),
        setattr(data, "data_source", "gre_mre"), 
    ]
},
# this is on-scanner M/P from Kevin's IQ inputs (eg series 5=IQ, 501=M/P)
{   'name':'mayo_ge_epi_mre',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'epimre'),
        lambda data: not data.get('SeriesDescription', '').startswith(('PE', 'FE', 'SS', 'Stiffness', 'RGB', 'Storage', 'Loss', 'Divergence')),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        lambda data: 'PROCESSED' in data.get('ImageType',''), # on-scanner M/P data
        lambda data: str(data.get('SeriesNumber',0)).endswith("1"), # on-scanner M/P data will end in 1, wave will not
        lambda data: get_private_float_or_zero(data,MRE_PRIVATE_TAGS['GEpolarizations_epi']) <= 2, # don't flag on 3D data
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_ge"),
        setattr(data, "data_source", "seepi_mre"),
    ]
},

# 'raw' IQ data from kevin glaser EPI MRE, GE sequence name epimre
# GeSequence == epimre could be 2D or 3D, use 
# on-scanner IQ is ORIGINAL/PRIMARY/OTHER
# on-scanner MP is DERIVED/SECONDARY/PROCESSED (which is incorrect, but here we are), along with the wave and other contrasts
{   'name':'mayo_ge_epi_mre_iq',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'epimre'),
        # exclude on-scanner recon data and RGB
        lambda data: not data.get('SeriesDescription', '').startswith(('PE', 'FE', 'SS', 'Stiffness', 'RGB', 'Storage', 'Loss', 'Divergence')),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        # exclude 3D data where polarizations > 2
        lambda data: get_private_float_or_zero(data,MRE_PRIVATE_TAGS['GEpolarizations_epi']) <= 2,
        lambda data: 'ORIGINAL'  in data.get('ImageType',''), # on-scanner IQ data
        lambda data: 'PRIMARY'   in data.get('ImageType',''), 
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_iqepi"), # note: mre_iqepi has no handler because we use m/p and not iq
        setattr(data, "data_source", "seepi_mre"), 
        
    ]
},
# try to flag on-scanner recon contrasts to exclude them from the grouping
{   'name':'mayo_ge_epi_mre_onscanner',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'epimre'),
        lambda data: 'SECONDARY'  in data.get('ImageType',''), # on-scanner recon
        lambda data: 'DERIVED'    in data.get('ImageType',''),
        lambda data: 'MMDI3D'     not in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_ge_other_onscanner"),
        # setattr(data, "data_source", "seepi_mre"), 
    ]
},


#arrived with Free Breathing data, mag and phase image types are now tagged ORIGINAL/PRIMARY/MAG/MAGZ
#and ORIGINAL/PRIMARY/PHASE/PHASEZ
{   'name':'mayo_ge_epi_mre_mag',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'epimre'),
        lambda data: not data.get('SeriesDescription', '').startswith(('PE', 'FE', 'SS', 'Stiffness', 'RGB', 'Storage', 'Loss', 'Divergence')),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        # lambda data: 'ORIGINAL'  in data.get('ImageType',''),
        # lambda data: 'PRIMARY'   in data.get('ImageType',''), 
        lambda data: 'MAG'       in data.get('ImageType',''), # on-scanner MP data
        lambda data: get_private_float_or_zero(data,MRE_PRIVATE_TAGS['GEpolarizations_epi']) <= 2,
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_mag"),
        # append_dataset(data, "label", "mre_ge"), # todo: this shouldn't be necessary for MP data... but workflow doesn't pick up previous
        setattr(data, "data_source", "seepi_mre"), 
    ]
},
{   'name':'mayo_ge_epi_mre_phs',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'epimre'),
        lambda data: not data.get('SeriesDescription', '').startswith(('PE', 'FE', 'SS', 'Stiffness', 'RGB', 'Storage', 'Loss', 'Divergence')),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        # lambda data: 'ORIGINAL'  in data.get('ImageType',''), 
        # lambda data: 'PRIMARY'   in data.get('ImageType',''), 
        lambda data: 'PHASE'     in data.get('ImageType',''), # on-scanner MP data
        lambda data: get_private_float_or_zero(data,MRE_PRIVATE_TAGS['GEpolarizations_epi']) <= 2,
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_phs"),
        # append_dataset(data, "label", "mre_ge"), # todo: this shouldn't be necessary for MP data... but workflow doesn't pick up previous
        setattr(data, "data_source", "seepi_mre"), 
    ]
},


### Roger's IQ MRE (16 images, 4 idk, 4 mag, 8 phase)
{   'name':'mayo_ge_iqgre_mre',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'iqmre2d'),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        lambda data: 'SECONDARY' not in data.get('ImageType',''), # on-scanner wave data
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_iqgre"),
        setattr(data, "data_source", "Mayo_IQGRE"), # iqgre_mre #GE Mayo IQGRE
    ]
},
### Mayo Iron-overload MRE variants (16 images, 4 idk, 4 mag, 8 phase)
{   'name':'mayo_ge_epi_mre_iron',
    'rules': [
        lambda data: private_value_contains(data,MRE_PRIVATE_TAGS['GESequence'],'epimre_iron'),
        # lambda data: 'DERIVED' not in data.get('ImageType',''), # on-scanner wave and elasto data
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mayo_iron"),
        setattr(data, "data_source", "GE Mayo SEEPI Iron"), 
    ]
},
{   'name':'mayo_ge_se_iron_mre',
    'rules': [
        lambda data: private_value_contains(data,MRE_PRIVATE_TAGS['GESequence'],'se_iron_mre'),
        # lambda data: 'DERIVED' not in data.get('ImageType',''), # on-scanner wave and elasto data
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mayo_iron"),
        setattr(data, "data_source", "GE Mayo SE Iron"), 
    ]
},

# These rules cover Roger's EPINEX tool for 2D free-breathing
{   'name':'mayo_ge_epinex_mag',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'epimre'),
        lambda data: not data.get('SeriesDescription', '').startswith(('PE', 'FE', 'SS', 'Stiffness', 'RGB', 'Storage', 'Loss', 'Divergence')),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        lambda data: 'MAGZ' in data.get('ImageType',''), # EPINEX ORIGINAL\PRIMARY\MAG\MAGZ
        lambda data: str(data.get('SeriesNumber',0)).endswith("1"), # on-scanner M/P data will end in 1, wave will not
        lambda data: get_private_float_or_zero(data,MRE_PRIVATE_TAGS['GEpolarizations_epi']) <= 2, # don't flag on 3D data
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_mag"),
        setattr(data, "data_source", "seepi_mre"),
    ]
},
{   'name':'mayo_ge_epinex_phs',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'epimre'),
        lambda data: not data.get('SeriesDescription', '').startswith(('PE', 'FE', 'SS', 'Stiffness', 'RGB', 'Storage', 'Loss', 'Divergence')),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        lambda data: 'PHASEDIFFZ' in data.get('ImageType',''), # EPINEX ORIGINAL\PRIMARY\MAG\MAGZ
        lambda data: str(data.get('SeriesNumber',0)).endswith("1"), # on-scanner M/P data will end in 1, wave will not
        lambda data: get_private_float_or_zero(data,MRE_PRIVATE_TAGS['GEpolarizations_epi']) <= 2, # don't flag on 3D data
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "mre_phs"),
        setattr(data, "data_source", "seepi_mre"),
    ]
},

] # RULES_MAYO

# GE rules for 3DMRE IQ data
RULES_3VMRE_WIP = [
# 3V EPI stored polarizations in 0019,107e (VR = SS, signed short (16 bit))
{
    'name':'ge_3vmre_iq',
    'rules': [
        lambda data: private_value_equals(data,MRE_PRIVATE_TAGS['GESequence'],'epimre'),
        #lambda data: not data.get('SeriesDescription', '').startswith(('PE', 'FE', 'SS', 'Stiffness', 'RGB', 'Storage', 'Loss', 'Divergence', 'Magnitude', 'Confidence')),
        lambda data: data.get('PhotometricInterpretation', '') != 'RGB',
        lambda data: 'PRIMARY'  in data.get('ImageType',''), #  on-scanner recon has SECONDARY
        lambda data: get_private_float_or_zero(data,MRE_PRIVATE_TAGS['GEpolarizations_epi']) > 2,

    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3v_iq"),
        setattr(data, "data_source", "3vmmdi"),
    ]
},

{
    'name':'philips_3vmre_mag',
    'rules': [
        lambda data: 'ORIGINAL' in data.get('ImageType',''),
        lambda data: 'M' in data.get('ImageType',''),
        lambda data: 'SE' in data.get('ImageType',''),
        lambda data: data.get('NumberOfTemporalPositions',0) > 1,
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "3dmre_mag"),
        setattr(data, "data_source", "3vmmdi"),
    ]
},
{
    'name':'philips_3vmre_phs', # applies to gre and epi
    'rules': [
        lambda data: 'ORIGINAL' in data.get('ImageType',''),
        lambda data: 'P' in data.get('ImageType',''),
        lambda data: 'MRE' in data.get('ImageType',''),
        lambda data: data.get('NumberOfTemporalPositions',0) > 1,
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "3dmre_phs"),
        setattr(data, "data_source", "3vmmdi"), 
    ]
},

{
    'name':'siemens_3dmre_wip_mag', # applies to gre and epi
    'rules': [
        lambda data: 'M' in data.get('ImageType',''),
        lambda data: 'WIP_epseMRE' in data.get('SequenceName',''),
        lambda data: get_siemens_polarizations(data) >= 3,
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "3dmre_mag"),
        setattr(data, "data_source", "3vmmdi"), 
    ]
},
{
    'name':'siemens_3dmre_wip_phs', # applies to gre and epi
    'rules': [
        lambda data: 'P' in data.get('ImageType',''),
        lambda data: not any(curl in data.get('ImageType','') for curl in ['CX', 'CY', 'CZ']),
        lambda data: ('WIP_epseMRE' in data.get('SequenceName','') or ('WIP_e_' in data.get('SequenceName',''))),
        lambda data: get_siemens_polarizations(data) >= 3,
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "3dmre_phs"),
        setattr(data, "data_source", "3vmmdi"), 
    ]
},
{
    'name':'siemens_3dmre_wip_curl', # applies to gre and epi
    'rules': [
        lambda data: 'P' in data.get('ImageType',''),
        lambda data: any(curl in data.get('ImageType','') for curl in ['CX', 'CY', 'CZ']),
        lambda data: ('WIP_epseMRE' in data.get('SequenceName','') or ('WIP_e_' in data.get('SequenceName',''))),
        lambda data: get_siemens_polarizations(data) >= 3,
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "mre_other_curl"),
    ]
},


{
    'name':'uih_3dmre_wip_mag', # applies to gre and epi
    'rules': [
        lambda data: 'MAG' in data.get('ImageType',''),
        lambda data: ('epi_se_mre3d' in data.get('SequenceName','')),
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "3dmre_mag"),
        setattr(data, "data_source", "3vmmdi"), 
    ]
},
{
    'name':'uih_3dmre_wip_phs', # applies to gre and epi
    'rules': [
        lambda data: 'PHASE' in data.get('ImageType',''),
        lambda data: ('epi_se_mre3d' in data.get('SequenceName','')),
    ],
    'criteria': all,
    'action': lambda data: [
        append_dataset(data, "label", "3dmre_phs"),
        setattr(data, "data_source", "3vmmdi"), 
    ]
},

]


RULES_3DMMDI =[
{   'name':'3vmre_mag',
    'rules': [
        lambda data: 'MAGRMS' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_mag_rms"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_mag_x',
    'rules': [
        lambda data: 'MAGX' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_mag_x"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_mag_y',
    'rules': [
        lambda data: 'MAGY' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_mag_y"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_mag_z',
    'rules': [
        lambda data: 'MAGZ' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_mag_z"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_phs_x',
    'rules': [
        lambda data: 'PHSDIFFX' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_phs_x"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_phs_y',
    'rules': [
        lambda data: 'PHSDIFFY' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_phs_y"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_phs_z',
    'rules': [
        lambda data: 'PHSDIFFZ' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_phs_z"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_stiff',
    'rules': [
        lambda data: 'STIFFNESS' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
        # todo: exclude checkered stiffness
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_stiff"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_conf',
    'rules': [
        lambda data: 'CONFIDENCE' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_conf"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_curl_x',
    'rules': [
        lambda data: 'CURLX' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_curl_x"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_curl_y',
    'rules': [
        lambda data: 'CURLY' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_curl_y"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_curl_z',
    'rules': [
        lambda data: 'CURLZ' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_curl_z"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_divergence',
    'rules': [
        lambda data: 'DIVERGENCE' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_divergence"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_storage',
    'rules': [
        lambda data: 'STORAGE_MOD' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_storage"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_loss',
    'rules': [
        lambda data: 'LOSS_MOD' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_loss"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
{   'name':'3vmre_atten',
    'rules': [
        lambda data: 'ATTENUATION' in data.get('ImageType',''),
        lambda data: 'MMDI3D' in data.get('ImageType',''),
    ],
    'criteria': all,
    'action':lambda data: [
        append_dataset(data, "label", "3dmre_attenuation"),
        setattr(data, "data_source", "MMDI 3D"),
    ]
},
# TODO volumetric strain
]

MRE_RULES_2D = [] \
    + RULES_CANON_MRE \
    + RULES_PHILIPS_MRE \
    + RULES_SIEMENS_MRE \
    + RULES_GE_MRE \
    + RULES_MAYO_GE \
    + RULES_MMDI2D

MRE_RULES_3D = [] \
    + RULES_3VMRE_WIP \
    + RULES_3DMMDI

MRE_RULES = MRE_RULES_2D + MRE_RULES_3D

