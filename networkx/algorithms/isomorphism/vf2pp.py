"""
***************
VF2++ Algorithm
***************

An implementation of the VF2++ algorithm [1]_ for Graph Isomorphism testing.

The simplest interface to use this module is to call:

`vf2pp_is_isomorphic`: check whether two graphs are isomorphic.
`vf2pp_isomorphism`: obtain the node isomorphism mapping between two graphs,
if they are isomorphic.
`vf2pp_all_isomorphisms`: generate all possible isomorphism mappings between
two graphs, if isomorphic.

`vf2pp_subgraph_is_isomorphic`: check whether a specified graph
is isomorphic to an induced subgraph of the other graph.
`vf2pp_subgraph_isomorphism`: obtain the node isomorphism mapping between a
specified graph and any induced subgraph of the other graph, if possible.
`vf2pp_all_subgraph_isomorphisms`: generate all possible isomorphism mappings
between the specified induced subgraph and the graph.

`vf2pp_is_monomorphic`: check whether two graphs are monomorphic. That is,
the node and edge sets of one are subsets of the other's node and edge sets.
`vf2pp_monomorphism`: obtain the node monomorphism mapping between a
specified graph and any subgraph of the other graph, if possible.
`vf2pp_all_monomorphisms`: generate all possible monomorphism mappings
between the specified subgraph and the graph.

Introduction
------------
The VF2++ algorithm, follows a similar logic to that of VF2, while also
introducing new easy-to-check cutting rules and determining the optimal access
order of nodes. It is also implemented in a non-recursive manner, which saves
both time and space, when compared to its previous counterpart.

An improved node ordering is obtained after taking into consideration both the
degree and the label rarity of each node.
This way we consider the nodes that eliminate the most branches of the possible
mapping search tree, so we can cut out unfruitful branches early in the process.

Warning: The VF2++ paper uses the symbols ``G1`` and ``G2`` for the two graphs of
interest just as the VF2 paper does. But for subgraph functions the first graph
is smaller in VF2++ while the second is smaller for VF2 and for ISMAGS. This
implementation, VF2pp, matches the VF2 and ISMAGS notation with the second
input being no larger than the first. To avoid confusion with the papers we
name the graphs ``FG`` and ``SG`` for full graph and smaller graph. For VF2pp,
``SG`` corresponds to the paper's ``G1`` while ``FG`` corresponds to ``G2``. This
does not matter for the isomorphism functions (where the graphs have the same size).

Examples
--------

Suppose SG and FG are Isomorphic Graphs. Verification is as follows:

Without node labels:

>>> import networkx as nx
>>> SG = nx.path_graph(4)
>>> FG = nx.path_graph(4)
>>> nx.vf2pp_is_isomorphic(FG, SG, node_label=None)
True
>>> map = nx.vf2pp_isomorphism(FG, SG, node_label=None)
>>> map == {1: 1, 2: 2, 0: 0, 3: 3}
True

With node labels:

>>> nx.set_node_attributes(SG, dict(zip(SG, ["blue", "red", "cyan", "pink"])), "label")
>>> nx.set_node_attributes(FG, dict(zip(FG, ["blue", "red", "cyan", "pink"])), "label")
>>> nx.vf2pp_is_isomorphic(FG, SG, node_label="label")
True
>>> map = nx.vf2pp_isomorphism(FG, SG, node_label="label")
>>> map == {1: 1, 2: 2, 0: 0, 3: 3}
True

For subgraph isomorphism we look for induced subgraphs of FG that are
isomorphic to SG. The process is similar to graph isomorphism with a
different function:

>>> SG = nx.path_graph(3)
>>> FG = nx.path_graph(4)
>>> nx.vf2pp_subgraph_is_isomorphic(FG, SG, node_label=None)
True
>>> map = nx.vf2pp_subgraph_isomorphism(FG, SG, node_label=None)
>>> map == {1: 1, 2: 2, 0: 0}
True

With node labels:

>>> nx.set_node_attributes(SG, dict(zip(SG, ["blue", "red", "cyan"])), "label")
>>> nx.set_node_attributes(FG, dict(zip(FG, ["blue", "red", "cyan", "pink"])), "label")
>>> nx.vf2pp_subgraph_is_isomorphic(FG, SG, node_label="label")
True
>>> map = nx.vf2pp_subgraph_isomorphism(FG, SG, node_label="label")
>>> map == {1: 1, 2: 2, 0: 0}
True

For subgraph monomorphism we look for possibly non-induced subgraphs
of FG that are isomorphic to SG. That means we only need a subset of nodes
and edges of the first that map to nodes and edges of the second. But
not all edges in the second graph need to be mapped to, even if that edge
involves two nodes that are mapped to.

A classic example of this is a path graph mapping to a subgraph of a
cycle graph with the same number of nodes. The missing edge in the path
graph means that no subgraph isomorphism exists. But a monomorphism exists
because not all induced edges need to be mapped to.

>>> SG = nx.path_graph(4)
>>> FG = nx.cycle_graph(4)
>>> nx.vf2pp_is_monomorphic(FG, SG, node_label=None)
True
>>> map = nx.vf2pp_monomorphism(FG, SG, node_label=None)
>>> map == {1: 0, 2: 1, 0: 3, 3: 2}
True

With node labels:

>>> nx.set_node_attributes(SG, dict(zip(SG, ["blue", "red", "cyan", "pink"])), "label")
>>> nx.set_node_attributes(FG, dict(zip(FG, ["blue", "red", "cyan", "pink"])), "label")
>>> nx.vf2pp_is_monomorphic(FG, SG, node_label="label")
True
>>> map = nx.vf2pp_monomorphism(FG, SG, node_label="label")
>>> map == {1: 1, 2: 2, 0: 0, 3: 3}
True

References
----------
.. [1] Jüttner, Alpár & Madarasi, Péter. (2018). "VF2++—An improved subgraph
   isomorphism algorithm". Discrete Applied Mathematics. 242.
   https://doi.org/10.1016/j.dam.2018.02.018

"""

import collections
import operator

import networkx as nx

__all__ = [
    "vf2pp_isomorphism",
    "vf2pp_is_isomorphic",
    "vf2pp_all_isomorphisms",
    "vf2pp_subgraph_isomorphism",
    "vf2pp_subgraph_is_isomorphic",
    "vf2pp_all_subgraph_isomorphisms",
    "vf2pp_monomorphism",
    "vf2pp_is_monomorphic",
    "vf2pp_all_monomorphisms",
]

_GraphInfo = collections.namedtuple(
    "_GraphInfo",
    [
        "SG_fits",  # function to check if SG fits in FG for subgraph(or not) PT
        "MONO_fits",  # function to check if SG fits in FG for monomorphism(or not) PT
        "directed",
        "SG",
        "FG",
        "SG_labels",
        "FG_labels",
        "SG_degree",
        "FG_degree",
        "FG_by_label",
    ],
)

_StateInfo = collections.namedtuple(
    "_StateInfo",
    [
        "mapping",
        "rev_map",
        "T1",  # border_outgoing unmapped nodes connected from SG mapped nodes
        "T1_in",  # border_incoming of unmapped nodes connected from SG mapped nodes
        "T1_tilde",  # wilds (not mapped or on border)
        "T2",  # border_out of mapping in FG
        "T2_in",  # border_in of mapping in FG
        "T2_tilde",  # wilds (unseen nodes) in FG
    ],
)


@nx._dispatchable(graphs={"FG": 0, "SG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_isomorphism(FG, SG, node_label=None, default_label=None):
    """Return an isomorphic mapping between `SG` and `FG` if it exists.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for isomorphism.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Returns
    -------
    dict or None
        Node mapping if the two graphs are isomorphic. None otherwise.
    """
    pass


@nx._dispatchable(graphs={"SG": 0, "FG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_is_isomorphic(FG, SG, node_label=None, default_label=None):
    """Examines whether SG and FG are isomorphic.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for isomorphism.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Returns
    -------
    bool
        True if the two graphs are isomorphic, False otherwise.
    """
    pass


@nx._dispatchable(graphs={"FG": 0, "SG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_all_isomorphisms(FG, SG, node_label=None, default_label=None):
    """Yields all the possible mappings between SG and FG.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for isomorphism.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Yields
    ------
    dict
        Isomorphic mapping between the nodes in `SG` and `FG`.
    """
    pass


@nx._dispatchable(graphs={"FG": 0, "SG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_subgraph_isomorphism(FG, SG, node_label=None, default_label=None):
    """Return an isomorphic mapping between nodes of `SG` and `FG` if it exists.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for isomorphism.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Returns
    -------
    dict or None
        Isomorphism mapping nodes of one graph to nodes of the other.
        If not subgraph isomorphic, return None.
    """
    pass


@nx._dispatchable(graphs={"FG": 0, "SG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_subgraph_is_isomorphic(FG, SG, node_label=None, default_label=None):
    """Examines whether SG and FG are isomorphic.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for isomorphism.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Returns
    -------
    bool
        True if the two graphs are isomorphic, False otherwise.
    """
    pass


@nx._dispatchable(graphs={"FG": 0, "SG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_all_subgraph_isomorphisms(FG, SG, node_label=None, default_label=None):
    """Yields all the possible subgraph isomorphisms between SG and FG.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for subgraph isomorphisms.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Yields
    ------
    dict
        Subgraph isomorphisms mapping the nodes in `SG` to nodes in `FG`.
    """
    pass


@nx._dispatchable(graphs={"FG": 0, "SG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_monomorphism(FG, SG, node_label=None, default_label=None):
    """Return a monomorphic mapping between `SG` and `FG` if it exists.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for monomorphism.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Returns
    -------
    dict or None
        Node mapping if the two graphs are isomorphic. None otherwise.
    """
    pass


@nx._dispatchable(graphs={"FG": 0, "SG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_is_monomorphic(FG, SG, node_label=None, default_label=None):
    """Examines whether SG and FG are monomorphic.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for monomorphism.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Returns
    -------
    bool
        True if the two graphs are monomorphic, False otherwise.
    """
    pass


@nx._dispatchable(graphs={"FG": 0, "SG": 1}, node_attrs={"node_label": "default_label"})
def vf2pp_all_monomorphisms(FG, SG, node_label=None, default_label=None):
    """Yields all the possible monomorphisms between nodes of SG and FG.

    A monomorphism means that edges between two nodes in SG must connect the
    image nodes of those two nodes in FG, but that edges in FG do not have
    to have pre-image edges in SG. The mapping is injective not bijective.
    The mapped nodes have to maintain the SG connections, but not the SG
    disconnections. Maintaining edges and non-edges is provided by the
    subgraph isomorphism functions.

    Parameters
    ----------
    FG, SG : NetworkX Graph or MultiGraph instances.
        The two graphs to check for isomorphism.

    node_label : str, optional
        The name of the node attribute to be used when comparing nodes.
        The default is ``None``, meaning node attributes are not considered
        in the comparison. Any node that doesn't have the `node_label`
        attribute uses `default_label` instead.

    default_label : scalar
        Default value to use when a node doesn't have an attribute
        named `node_label`. Default is ``None``.

    Yields
    ------
    dict
        Isomorphic mapping between the nodes in `SG` and `FG`.
    """
    pass


def _all_morphisms(FG, SG, node_label, default_label, PT):
    pass


def _init_info(FG, SG, node_label, default_label, PT):
    pass


def _matching_order(graph_info):
    """The node ordering as introduced in VF2++.

    Notes
    -----
    Taking into account the structure of the Graph and the node labeling, the
    nodes are placed in an order such that, most of the unfruitful/infeasible
    branches of the search space can be pruned on high levels, significantly
    decreasing the number of visited states. The premise is that, the algorithm
    will be able to recognize inconsistencies early, proceeding to go deep into
    the search tree only if it's needed.

    Returns
    -------
    node_order: list
        The ordering of the nodes.
    """
    pass


def _find_candidates(u, graph_info, state_info):
    """Given node u of SG, finds the candidates of u from FG."""
    pass


def _find_candidates_Di(u, graph_info, state_info):
    pass


def _feasibility(node1, node2, graph_info, state_info):
    """Given a candidate pair of nodes u and v from SG and FG respectively,
    checks if it's feasible to extend the mapping, i.e. if u and v can be matched.

    Notes
    -----
    This function performs all the necessary checking by applying both consistency
    and cutting rules.
    """
    pass


def _feasible_look_ahead(u, v, graph_info, state_info):
    pass


def _feasible_node_pair(u, v, graph_info, state_info):
    pass


def _update_Tinout(new_node1, new_node2, graph_info, state_info):
    """Updates the Ti/Ti_out (i=1,2) when a new node pair u-v is added to the mapping.

    Notes
    -----
    This function should be called right after the feasibility checks are passed,
    and node1 is mapped to node2. The purpose of this function is to avoid brute
    force computing of Ti/Ti_out by iterating over all nodes of the graph and
    checking which nodes satisfy the necessary conditions. Instead, in every step
    of the algorithm we focus exclusively on the two nodes that are being added
    to the mapping, incrementally updating Ti/Ti_out.
    """
    pass


def _restore_Tinout(popped_node1, popped_node2, graph_info, state_info):
    """Restores the previous version of Ti/Ti_out when a node pair is deleted
    from the mapping.
    """
    pass


def _restore_Tinout_Di(popped_node1, popped_node2, graph_info, state_info):
    # If the node to remove from the mapping has >=1 covered neighbor, add it to T1.
    pass
