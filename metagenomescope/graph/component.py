# Copyright (C) 2016-- Marcus Fedarko, Jay Ghurye, Todd Treangen, Mihai Pop
# Authored by Marcus Fedarko
#
# This file is part of MetagenomeScope.
#
# MetagenomeScope is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# MetagenomeScope is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with MetagenomeScope.  If not, see <http://www.gnu.org/licenses/>.

from .subgraph import Subgraph


class Component(Subgraph):
    """Represents a weakly connected component in an assembly graph."""

    def __init__(
        self,
        unique_id,
        nodes,
        edges,
        patterns,
        node_centric=True,
        length_field="length",
        record_node_names=True,
        count_positive_names=True,
    ):
        """Initializes this Component object.

        Parameters
        ----------
        unique_id: int
            Unique (with respect to all other Components) integer ID of this
            Component.

        nodes: list of Node

        edges: list of Edge

        patterns: list of Pattern

        node_centric: bool

        length_field: str

        record_node_names: bool

        count_positive_names: bool
        """
        # unique size rank index of this component (the cc in the graph with
        # the most nodes has size rank 1, the next biggest one has size rank 2,
        # etc). We store this to make searching through the graph easier.
        self.cc_num = None

        super().__init__(
            unique_id,
            f"TempComponentID{unique_id}",
            nodes,
            edges,
            patterns,
            node_centric=node_centric,
            length_field=length_field,
            record_node_names=record_node_names,
            # make sure to pass this on, to make sure that GML files / etc
            # don't have unnecessary counting work done:
            # https://github.com/marbl/MetagenomeScope/pull/518
            count_positive_names=count_positive_names,
        )

    def set_cc_num(self, cc_num):
        """Updates the component number of this component and its children."""
        self.cc_num = cc_num
        self.name = f"cc{self.cc_num}_id{self.unique_id}"
        for obj in self.get_objs():
            obj.set_cc_num(cc_num)
